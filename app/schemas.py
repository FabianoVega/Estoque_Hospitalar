from datetime import date, datetime
from typing import Annotated, Literal
from pydantic import BaseModel, BeforeValidator, Field, field_validator, ConfigDict, EmailStr
from uuid import UUID
from unicodedata import category, normalize



class EmailCadastroSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=100)

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, valor):
        if isinstance(valor, str):
            return valor.strip().casefold()
        return valor


DesafioCadastro = Annotated[str, Field(min_length=32, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")]
ComprovanteEmail = Annotated[str, Field(min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]+$")]


class SolicitarCodigoCadastroSchema(EmailCadastroSchema):
    desafio: DesafioCadastro | None = Field(default=None, repr=False)


class ConfirmarEmailCadastroSchema(EmailCadastroSchema):
    desafio: DesafioCadastro = Field(repr=False)
    codigo: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]+$", repr=False)


class CredenciaisSchema(EmailCadastroSchema):
    senha: str = Field(min_length=1, max_length=72, repr=False)

    @field_validator("senha")
    @classmethod
    def validar_limite_senha(cls, valor):
        if "\x00" in valor:
            raise ValueError("Senha contém caractere não permitido.")
        if len(valor.encode("utf-8")) > 72:
            raise ValueError("Senha excede o limite de 72 bytes.")
        return valor


class UsuarioSchema(CredenciaisSchema):
    nome: str = Field(min_length=2, max_length=100)
    senha: str = Field(min_length=8, max_length=72, repr=False)
    comprovante_email: ComprovanteEmail | None = Field(default=None, repr=False)

    @field_validator("nome", mode="before")
    @classmethod
    def limpar_nome(cls, valor):
        return limpar_rotulo(valor)

    @field_validator("senha")
    @classmethod
    def validar_composicao_senha(cls, valor):
        if not any(category(caractere) == "Lu" for caractere in valor):
            raise ValueError("Inclua pelo menos uma letra maiúscula.")

        if not any(category(caractere) == "Nd" for caractere in valor):
            raise ValueError("Inclua pelo menos um número.")

        if not any(
            category(caractere).startswith(("P", "S"))
            for caractere in valor
        ):
            raise ValueError("Inclua pelo menos um caractere especial.")

        return valor


class LoginSchema(CredenciaisSchema):
    pass

def texto_para_banco(valor):
    if isinstance(valor, str) and (
        "\x00" in valor or any(category(caractere) == "Cs" for caractere in valor)
    ):
        raise ValueError("Texto contém caractere não permitido.")
    return valor


def limpar_rotulo(valor):
    if isinstance(valor, str):
        valor = normalize("NFC", valor.strip())
        if any(category(caractere) in ("Cc", "Cs") for caractere in valor):
            raise ValueError("Texto contém caractere não permitido.")
    return valor


GrupoItem = Literal["medicamento", "material"]
IdCadastro = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]
Rotulo = Annotated[str, BeforeValidator(limpar_rotulo), Field(min_length=1, max_length=100)]
Unidade = Annotated[str, BeforeValidator(limpar_rotulo), Field(min_length=1, max_length=50)]
Descricao = Annotated[str, BeforeValidator(texto_para_banco), Field(max_length=2000)]


class CadastroAuxiliarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: Rotulo


class CategoriaItemSchema(CadastroAuxiliarSchema):
    grupo: GrupoItem


class CadastroAtivoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ativo: bool = Field(strict=True)


class LocalDestinoRespostaSchema(BaseModel):
    id: int
    nome: str
    ativo: bool


class CategoriaRespostaSchema(LocalDestinoRespostaSchema):
    grupo: GrupoItem


class ItemSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: Rotulo
    descricao: Descricao | None = ""


class MedicamentoSchema(ItemSchema):
    categoria_id: IdCadastro | None = None
    dosagem: float = Field(gt=0, allow_inf_nan=False, strict=True)
    unidade_dosagem: Unidade


class MaterialSchema(ItemSchema):
    categoria_id: IdCadastro
    unidade_controle: Unidade
    especificacao: Annotated[str, BeforeValidator(limpar_rotulo), Field(max_length=200)] = ""


class ItemRespostaSchema(BaseModel):
    id: int
    nome: str
    descricao: str | None
    grupo: GrupoItem
    categoria_id: int | None
    dosagem: float | None
    unidade_dosagem: str | None
    unidade_controle: str | None
    especificacao: str | None
    possui_lotes: bool
    possui_movimentacoes: bool


class LoteSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    numero_lote: Rotulo
    data_validade: date | None = None


class ReferenciaItemEstoqueSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    grupo: GrupoItem
    dosagem: float | None
    unidade_dosagem: str | None
    unidade_controle: str | None
    especificacao: str | None


class LoteListagemSchema(BaseModel):
    id: int
    numero_lote: str
    data_validade: date | None
    quantidade: int
    item: ReferenciaItemEstoqueSchema


class MovimentacaoListagemSchema(BaseModel):
    id: int
    tipo_movimentacao: Literal["entrada", "saida"]
    numero_lote: str
    quantidade: int
    data_movimentacao: datetime
    local_destino: str | None
    estorno_de_id: int | None = None
    item: ReferenciaItemEstoqueSchema


class PaginaLotesSchema(BaseModel):
    itens: list[LoteListagemSchema]
    proximo_antes_id: int | None


class PaginaMovimentacoesSchema(BaseModel):
    itens: list[MovimentacaoListagemSchema]
    proximo_antes_id: int | None


class MovimentacaoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chave_operacao: UUID
    tipo_movimentacao: Literal["entrada", "saida"]
    quantidade: int = Field(
        strict=True,
        gt=0,
        le=1_000_000
    )
    descricao: Annotated[str, BeforeValidator(texto_para_banco), Field(max_length=500)] = ""

class EntradaEstoqueSchema(MovimentacaoSchema):
    tipo_movimentacao: Literal["entrada"] = "entrada"
class SaidaEstoqueSchema(MovimentacaoSchema):
    tipo_movimentacao: Literal["saida"] = "saida"
    local_destino_id: IdCadastro

class EstornoEstoqueSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chave_operacao: UUID
    motivo: Annotated[str, BeforeValidator(limpar_rotulo), Field(min_length=5, max_length=500)]


class UsuarioRespostaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    funcao: str
    admin: bool


class UsuarioAdministracaoSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    funcao: str
    ativo: bool
    admin: bool
    email_confirmado_em: datetime | None = None


class UsuarioAcessoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    funcao: Literal[
        "",
        "farmaceutico",
        "enfermagem",
        "consulta"
    ]
    ativo: bool = Field(strict=True)
