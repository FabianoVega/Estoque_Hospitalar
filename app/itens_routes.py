from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy import exists, select, update, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dependences import exigir_farmaceutico, pegar_sessao, pegar_usuario_atual
from app.schemas import GrupoItem, ItemRespostaSchema, MaterialSchema, MedicamentoSchema
from database.model import CategoriaItem, Lote, Medicamento, Movimentacao, Usuario


itens_router = APIRouter(prefix="/estoque", tags=["estoque"])
Leitor = Annotated[Usuario, Depends(pegar_usuario_atual)]
Farmaceutico = Annotated[Usuario, Depends(exigir_farmaceutico)]
Sessao = Annotated[Session, Depends(pegar_sessao)]
IdPositivo = Annotated[int, Path(gt=0)]
FiltroCategoria = Annotated[int | None, Query(gt=0)]
FiltroNome = Annotated[str | None, Query(min_length=1, max_length=100)]
Limite = Annotated[int, Query(ge=1, le=100)]
Inicio = Annotated[int, Query(ge=0)]


def _resposta(item, possui_lotes=False, possui_movimentacoes=False):
    return ItemRespostaSchema(
        id=item.id,
        nome=item.nome,
        descricao=item.descricao,
        grupo=item.grupo,
        categoria_id=item.categoria_id,
        dosagem=item.dosagem,
        unidade_dosagem=item.unidade_dosagem,
        unidade_controle=item.unidade_controle,
        especificacao=item.especificacao,
        possui_lotes=possui_lotes,
        possui_movimentacoes=possui_movimentacoes,
    )


def _consulta_com_vinculos():
    return select(
        Medicamento,
        exists().where(Lote.medicamento_id == Medicamento.id),
        exists().where(Movimentacao.medicamento_id == Medicamento.id),
    )


def _listar(session, grupo, categoria_id, nome, inicio, limite):
    consulta = _consulta_com_vinculos()
    if grupo is not None:
        consulta = consulta.where(Medicamento.grupo == grupo)
    if categoria_id is not None:
        consulta = consulta.where(Medicamento.categoria_id == categoria_id)
    if nome is not None:
        termo = nome.strip()
        if not termo or "\x00" in termo:
            raise HTTPException(status_code=422, detail="Informe um nome válido para a busca.")
        consulta = consulta.where(Medicamento.nome.icontains(termo, autoescape=True))
    registros = session.execute(consulta.order_by(Medicamento.id).offset(inicio).limit(limite))
    return [_resposta(item, lotes, movimentacoes) for item, lotes, movimentacoes in registros]


@itens_router.get("/medicamentos")
def get_medicamentos(
    usuario_atual: Leitor,
    session: Sessao,
    limite: Limite = 20,
    inicio: Inicio = 0,
    nome: FiltroNome = None,
    categoria_id: FiltroCategoria = None,
) -> list[ItemRespostaSchema]:
    return _listar(session, "medicamento", categoria_id, nome, inicio, limite)


@itens_router.get("/itens")
def listar_itens(
    usuario_atual: Leitor,
    session: Sessao,
    limite: Limite = 20,
    inicio: Inicio = 0,
    grupo: GrupoItem | None = None,
    nome: FiltroNome = None,
    categoria_id: FiltroCategoria = None,
) -> list[ItemRespostaSchema]:
    return _listar(session, grupo, categoria_id, nome, inicio, limite)


def _consultar_item(session, item_id, grupo=None):
    consulta = _consulta_com_vinculos().where(Medicamento.id == item_id)
    if grupo is not None:
        consulta = consulta.where(Medicamento.grupo == grupo)
    registro = session.execute(consulta).one_or_none()
    if registro is None:
        raise HTTPException(status_code=404, detail="Item não encontrado.")
    return _resposta(*registro)


@itens_router.get("/medicamentos/{medicamento_id}")
def ler_medicamento(
    medicamento_id: IdPositivo, usuario_atual: Leitor, session: Sessao,
) -> ItemRespostaSchema:
    return _consultar_item(session, medicamento_id, "medicamento")


@itens_router.get("/itens/{item_id}")
def ler_item(item_id: IdPositivo, usuario_atual: Leitor, session: Sessao) -> ItemRespostaSchema:
    return _consultar_item(session, item_id)


def _validar_categoria(session, categoria_id, grupo):
    if categoria_id is None:
        return
    categoria = session.scalar(
        select(CategoriaItem.id)
        .where(
            CategoriaItem.id == categoria_id,
            CategoriaItem.grupo == grupo,
            CategoriaItem.ativo.is_(True),
        )
        .with_for_update(read=True)
    )
    if categoria is None:
        raise HTTPException(
            status_code=422,
            detail="Selecione uma categoria ativa do grupo do item.",
        )


def _cadastrar_item(session, grupo, dados):
    _validar_categoria(session, dados.categoria_id, grupo)
    item = Medicamento(grupo=grupo, **dados.model_dump())
    try:
        session.add(item)
        session.flush()
        resposta = _resposta(item)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Já existe um item com essa identificação.")
    return resposta


@itens_router.post("/adicionar_medicamento", status_code=201)
def adicionar_medicamento(
    medicamento: MedicamentoSchema, session: Sessao, usuario_atual: Farmaceutico,
) -> ItemRespostaSchema:
    return _cadastrar_item(session, "medicamento", medicamento)


@itens_router.post("/materiais", status_code=201)
def cadastrar_material(
    material: MaterialSchema, session: Sessao, usuario_atual: Farmaceutico,
) -> ItemRespostaSchema:
    return _cadastrar_item(session, "material", material)


def _bloquear_item(session, item_id, grupo):
    item = session.scalar(
        select(Medicamento)
        .where(Medicamento.id == item_id, Medicamento.grupo == grupo)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Item não encontrado.")
    return item


def _editar_item(session, item_id, grupo, dados):
    item = _bloquear_item(session, item_id, grupo)
    novos_dados = dados.model_dump()
    if "categoria_id" not in dados.model_fields_set:
        novos_dados.pop("categoria_id")
    mudancas = {
        campo: valor for campo, valor in novos_dados.items() if getattr(item, campo) != valor
    }
    tem_lote = exists().where(Lote.medicamento_id == item_id)
    tem_movimentacao = exists().where(Movimentacao.medicamento_id == item_id)
    alteracoes_da_ficha = mudancas.keys() - {"categoria_id"}
    if "categoria_id" in mudancas:
        _validar_categoria(session, mudancas["categoria_id"], grupo)

    try:
        if mudancas:
            comando = update(Medicamento).where(
                Medicamento.id == item_id,
                *(getattr(Medicamento, campo) == getattr(item, campo) for campo in novos_dados),
            )
            if alteracoes_da_ficha:
                comando = comando.where(~tem_movimentacao)
            if alteracoes_da_ficha - {"descricao"}:
                comando = comando.where(~tem_lote)
            resultado = session.execute(comando.values(**mudancas).execution_options(
                synchronize_session=False
            ))
            if resultado.rowcount != 1:
                raise HTTPException(
                    status_code=409,
                    detail="O item mudou ou possui vínculos que impedem a alteração. Consulte novamente.",
                )
            session.refresh(item)
        possui_lotes, possui_movimentacoes = session.execute(select(tem_lote, tem_movimentacao)).one()
        resposta = _resposta(item, possui_lotes, possui_movimentacoes)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Já existe um item com essa identificação.")
    return resposta


@itens_router.put("/medicamentos/{medicamento_id}")
def editar_medicamento(
    dados: MedicamentoSchema, medicamento_id: IdPositivo, session: Sessao, usuario_atual: Farmaceutico,
) -> ItemRespostaSchema:
    return _editar_item(session, medicamento_id, "medicamento", dados)


@itens_router.put("/materiais/{material_id}")
def editar_material(
    dados: MaterialSchema, material_id: IdPositivo, session: Sessao, usuario_atual: Farmaceutico,
) -> ItemRespostaSchema:
    return _editar_item(session, material_id, "material", dados)


def _excluir_item(session, item_id, grupo):
    _bloquear_item(session, item_id, grupo)
    comando = delete(Medicamento).where(
        Medicamento.id == item_id,
        ~exists().where(Lote.medicamento_id == item_id),
        ~exists().where(Movimentacao.medicamento_id == item_id),
    )
    try:
        resultado = session.execute(comando)
        if resultado.rowcount != 1:
            raise HTTPException(status_code=409, detail="O item possui lotes ou movimentações.")
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="O item possui vínculos no estoque.")
    return Response(status_code=204)


@itens_router.delete("/medicamentos/{medicamento_id}", status_code=204)
def excluir_medicamento(medicamento_id: IdPositivo, session: Sessao, usuario_atual: Farmaceutico):
    return _excluir_item(session, medicamento_id, "medicamento")


@itens_router.delete("/materiais/{material_id}", status_code=204)
def excluir_material(material_id: IdPositivo, session: Sessao, usuario_atual: Farmaceutico):
    return _excluir_item(session, material_id, "material")
