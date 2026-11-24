from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dependences import exigir_administrador, pegar_sessao, pegar_usuario_atual
from app.schemas import (
    CadastroAtivoSchema, CadastroAuxiliarSchema, CategoriaItemSchema,
    CategoriaRespostaSchema, GrupoItem, LocalDestinoRespostaSchema,
)
from database.model import CategoriaItem, LocalDestino, Usuario


cadastros_router = APIRouter(prefix="/cadastros", tags=["cadastros"])


def _resposta(registro):
    campos = {"id": registro.id, "nome": registro.nome, "ativo": registro.ativo}
    if isinstance(registro, CategoriaItem):
        campos["grupo"] = registro.grupo
    return campos


def _listar(consulta, modelo, incluir_inativos, inicio, limite):
    if not incluir_inativos:
        consulta = consulta.filter(modelo.ativo.is_(True))
    registros = consulta.order_by(modelo.nome, modelo.id).offset(inicio).limit(limite)
    return [_resposta(registro) for registro in registros]


def _cadastrar(session, modelo, dados):
    registro = modelo(**dados.model_dump(), nome_chave=dados.nome.casefold())
    try:
        session.add(registro)
        session.flush()
        resposta = _resposta(registro)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Já existe um cadastro com esse nome.")
    return resposta


def _alterar_atividade(session, modelo, registro_id, dados):
    registro = session.query(modelo).filter(modelo.id == registro_id).with_for_update().first()
    if registro is None:
        raise HTTPException(status_code=404, detail="Cadastro não encontrado.")
    registro.ativo = dados.ativo
    resposta = _resposta(registro)
    session.commit()
    return resposta


@cadastros_router.get("/categorias", response_model=list[CategoriaRespostaSchema])
def listar_categorias(
    grupo: GrupoItem | None = Query(default=None),
    incluir_inativos: bool = Query(default=False),
    inicio: int = Query(default=0, ge=0),
    limite: int = Query(default=20, ge=1, le=100),
    usuario: Usuario = Depends(pegar_usuario_atual),
    session: Session = Depends(pegar_sessao),
):
    consulta = session.query(CategoriaItem)
    if grupo is not None:
        consulta = consulta.filter(CategoriaItem.grupo == grupo)
    return _listar(consulta, CategoriaItem, incluir_inativos, inicio, limite)


@cadastros_router.post("/categorias", status_code=201, response_model=CategoriaRespostaSchema)
def cadastrar_categoria(
    dados: CategoriaItemSchema,
    administrador: Usuario = Depends(exigir_administrador),
    session: Session = Depends(pegar_sessao),
):
    return _cadastrar(session, CategoriaItem, dados)


@cadastros_router.patch("/categorias/{categoria_id}/ativo", response_model=CategoriaRespostaSchema)
def alterar_atividade_categoria(
    dados: CadastroAtivoSchema,
    categoria_id: int = Path(gt=0),
    administrador: Usuario = Depends(exigir_administrador),
    session: Session = Depends(pegar_sessao),
):
    return _alterar_atividade(session, CategoriaItem, categoria_id, dados)


@cadastros_router.get("/locais-destino", response_model=list[LocalDestinoRespostaSchema])
def listar_locais_destino(
    incluir_inativos: bool = Query(default=False),
    inicio: int = Query(default=0, ge=0),
    limite: int = Query(default=20, ge=1, le=100),
    usuario: Usuario = Depends(pegar_usuario_atual),
    session: Session = Depends(pegar_sessao),
):
    return _listar(session.query(LocalDestino), LocalDestino, incluir_inativos, inicio, limite)


@cadastros_router.post("/locais-destino", status_code=201, response_model=LocalDestinoRespostaSchema)
def cadastrar_local_destino(
    dados: CadastroAuxiliarSchema,
    administrador: Usuario = Depends(exigir_administrador),
    session: Session = Depends(pegar_sessao),
):
    return _cadastrar(session, LocalDestino, dados)


@cadastros_router.patch("/locais-destino/{local_id}/ativo", response_model=LocalDestinoRespostaSchema)
def alterar_atividade_local(
    dados: CadastroAtivoSchema,
    local_id: int = Path(gt=0),
    administrador: Usuario = Depends(exigir_administrador),
    session: Session = Depends(pegar_sessao),
):
    return _alterar_atividade(session, LocalDestino, local_id, dados)
