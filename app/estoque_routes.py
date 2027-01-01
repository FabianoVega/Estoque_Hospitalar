from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy.orm import Session

from app import estoque_servico
from app.dependences import exigir_farmaceutico, exigir_registro_saida, pegar_sessao, pegar_usuario_atual
from app.schemas import (
    EntradaEstoqueSchema, EstornoEstoqueSchema, GrupoItem, LoteSchema, PaginaLotesSchema,
    PaginaMovimentacoesSchema, SaidaEstoqueSchema,
)
from database.model import Usuario


estoque_route = APIRouter(prefix="/estoque", tags=["estoque"])

Sessao = Annotated[Session, Depends(pegar_sessao)]
Leitor = Annotated[Usuario, Depends(pegar_usuario_atual)]
Farmaceutico = Annotated[Usuario, Depends(exigir_farmaceutico)]
PodeRegistrarSaida = Annotated[Usuario, Depends(exigir_registro_saida)]
IdPositivo = Annotated[int, Path(ge=1)]
BuscaEstoque = Annotated[str | None, Query(min_length=1, max_length=100)]
LimiteListagem = Annotated[int, Query(ge=1, le=100)]
CursorEstoque = Annotated[int | None, Query(ge=1, le=2_147_483_647)]

_STATUS = {
    "nao_encontrado": 404,
    "conflito": 409,
    "invalido": 422,
    "falha": 500,
    "indisponivel": 503,
}


def _executar(servico, *args):
    try:
        return servico(*args)
    except estoque_servico.ErroEstoque as erro:
        raise HTTPException(status_code=_STATUS[erro.motivo], detail=str(erro)) from None


def _responder_movimentacao(response: Response, resultado: estoque_servico.ResultadoMovimentacao):
    if resultado.repetida:
        response.status_code = 200
    return resultado.dados


@estoque_route.get("/lotes", response_model=PaginaLotesSchema)
def listar_lotes_estoque(
    session: Sessao,
    usuario_atual: Leitor,
    grupo: GrupoItem | None = None,
    busca: BuscaEstoque = None,
    limite: LimiteListagem = 20,
    antes_id: CursorEstoque = None,
):
    return _executar(estoque_servico.listar_lotes_estoque, session, grupo, busca, limite, antes_id)


@estoque_route.post("/medicamentos/{medicamento_id}/lotes", status_code=201)
@estoque_route.post("/itens/{medicamento_id}/lotes", status_code=201)
def cadastrar_lote(dados: LoteSchema, medicamento_id: IdPositivo, session: Sessao, usuario_atual: Farmaceutico):
    return _executar(estoque_servico.cadastrar_lote, session, medicamento_id, dados)


@estoque_route.get("/medicamentos/{medicamento_id}/lotes")
@estoque_route.get("/itens/{medicamento_id}/lotes")
def listar_lotes(
    medicamento_id: IdPositivo,
    session: Sessao,
    usuario_atual: Leitor,
    limite: LimiteListagem = 20,
    inicio: Annotated[int, Query(ge=0)] = 0,
    vence_em_dias: Annotated[int | None, Query(ge=0, le=365)] = None,
    somente_com_saldo: bool = False,
):
    return _executar(
        estoque_servico.listar_lotes, session, medicamento_id, limite, inicio,
        vence_em_dias, somente_com_saldo,
    )


@estoque_route.post(
    "/lotes/{lote_id}/entradas",
    status_code=201,
    responses={200: {"description": "Entrada já registrada anteriormente"}},
)
def registrar_entrada(
    dados: EntradaEstoqueSchema,
    response: Response,
    lote_id: IdPositivo,
    session: Sessao,
    usuario_atual: Farmaceutico,
):
    resultado = _executar(estoque_servico.registrar_movimentacao, session, lote_id, usuario_atual.id, dados)
    return _responder_movimentacao(response, resultado)


@estoque_route.post(
    "/lotes/{lote_id}/saidas",
    status_code=201,
    responses={200: {"description": "Saída já registrada anteriormente"}},
)
def registrar_saida(
    dados: SaidaEstoqueSchema,
    response: Response,
    lote_id: IdPositivo,
    session: Sessao,
    usuario_atual: PodeRegistrarSaida,
):
    resultado = _executar(estoque_servico.registrar_movimentacao, session, lote_id, usuario_atual.id, dados)
    return _responder_movimentacao(response, resultado)


@estoque_route.post(
    "/movimentacoes/{movimentacao_id}/estorno",
    status_code=201,
    responses={200: {"description": "Estorno já registrado anteriormente"}},
)
def estornar_movimentacao(
    dados: EstornoEstoqueSchema,
    response: Response,
    movimentacao_id: Annotated[int, Path(ge=1, le=2_147_483_647)],
    session: Sessao,
    usuario_atual: Farmaceutico,
):
    resultado = _executar(estoque_servico.estornar_movimentacao, session, movimentacao_id, usuario_atual.id, dados)
    return _responder_movimentacao(response, resultado)


@estoque_route.get("/movimentacoes", response_model=PaginaMovimentacoesSchema)
def listar_movimentacoes_estoque(
    tipo: Literal["entrada", "saida"],
    session: Sessao,
    usuario_atual: Leitor,
    grupo: GrupoItem | None = None,
    busca: BuscaEstoque = None,
    limite: LimiteListagem = 20,
    antes_id: CursorEstoque = None,
):
    if tipo == "entrada":
        exigir_farmaceutico(usuario_atual)
    else:
        exigir_registro_saida(usuario_atual)
    return _executar(estoque_servico.listar_movimentacoes_estoque, session, tipo, grupo, busca, limite, antes_id)


@estoque_route.get("/lotes/{lote_id}/movimentacoes")
def listar_movimentacoes_lote(
    lote_id: int = Path(ge=1),
    limite: int = Query(default=20, ge=1, le=100),
    antes_id: int | None = Query(default=None, ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(pegar_usuario_atual),
):
    return _executar(estoque_servico.listar_movimentacoes_lote, session, lote_id, limite, antes_id)


@estoque_route.get("/resumo")
def consultar_resumo_estoque(
    session: Sessao,
    usuario_atual: Leitor,
    limite: LimiteListagem = 20,
    apos_id: Annotated[int | None, Query(ge=1)] = None,
    grupo: GrupoItem = "medicamento",
):
    return _executar(estoque_servico.consultar_resumo_estoque, session, limite, apos_id, grupo)
