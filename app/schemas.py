from pydantic import BaseModel, Field, field_validator, ConfigDict, FutureDate, EmailStr
from typing import Optional, Literal
from uuid import UUID
from unicodedata import category



class CredenciaisSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=100)
    senha: str = Field(min_length=1, max_length=72, repr=False)

    @field_validator("email", mode="before")
    @classmethod
    def normalizar_email(cls, valor):
        if isinstance(valor, str):
            return valor.strip().casefold()
        return valor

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

    @field_validator("nome", mode="before")
    @classmethod
    def limpar_nome(cls, valor):
        if isinstance(valor, str):
            return valor.strip()
        return valor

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

class MedicamentoSchema(BaseModel):
    @field_validator ("nome", mode="before")
    @classmethod
    def limpar_nome(cls, valor):
        if isinstance(valor, str):
            return valor.strip()
        return valor
    nome: str = Field(min_length=1, max_length=100)
    descricao: Optional[str]= ""
    dosagem: float = Field(gt=0, allow_inf_nan=False) #impede valores menores ou igual a 0 e valores nao numericos
    unidade_dosagem: str  # mg, ml, g, etc.

    class Config:
        from_attributes = True




class LoteSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    numero_lote: str = Field(min_length=1, max_length=100)
    data_validade: FutureDate

    @field_validator("numero_lote", mode="before")
    @classmethod
    def limpar_numero_lote(cls, valor):
        if isinstance(valor, str):
            return valor.strip()
        return valor

class MovimentacaoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chave_operacao: UUID
    tipo_movimentacao: Literal["entrada", "saida"]
    quantidade: int = Field(
        strict=True,
        gt=0,
        le=1_000_000
    )
    descricao: str = Field(default="", max_length=500)   

class EntradaEstoqueSchema(MovimentacaoSchema):
    tipo_movimentacao: Literal["entrada"] = "entrada"
class SaidaEstoqueSchema(MovimentacaoSchema):
    tipo_movimentacao: Literal["saida"] = "saida"

class UsuarioRespostaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    funcao: str


class UsuarioAdministracaoSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    funcao: str
    ativo: bool
    admin: bool


class UsuarioAcessoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    funcao: Literal[
        "",
        "farmaceutico",
        "enfermagem",
        "consulta"
    ]
    ativo: bool = Field(strict=True)