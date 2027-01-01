from datetime import datetime, time, timedelta, timezone
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session, load_only

from app.dependences import exigir_farmaceutico, exigir_registro_saida, pegar_sessao, pegar_usuario_atual
from app.schemas import (
    EntradaEstoqueSchema, GrupoItem, LoteSchema, PaginaLotesSchema,
    PaginaMovimentacoesSchema, SaidaEstoqueSchema, limpar_rotulo,
)
from database.model import SALDO_MAXIMO, LocalDestino, Lote, Medicamento, Movimentacao, Usuario

estoque_route = APIRouter(prefix="/estoque", tags=["estoque"])


def _lote_para_resposta(lote: Lote):
    return {
        "id": lote.id,
        "medicamento_id": lote.medicamento_id,
        "numero_lote": lote.numero_lote,
        "data_validade": lote.data_validade.date().isoformat() if lote.data_validade else None,
        "quantidade": lote.quantidade
    }


_colunas_item_listagem = load_only(
    Medicamento.id, Medicamento.nome, Medicamento.grupo, Medicamento.dosagem,
    Medicamento.unidade_dosagem, Medicamento.unidade_controle, Medicamento.especificacao,
)
BuscaEstoque = Annotated[str | None, Query(min_length=1, max_length=100)]
LimiteListagem = Annotated[int, Query(ge=1, le=100)]
CursorEstoque = Annotated[int | None, Query(ge=1, le=2_147_483_647)]


def _filtrar_listagem(consulta, grupo, busca):
    if grupo is not None:
        consulta = consulta.where(Medicamento.grupo == grupo)
    if busca is not None:
        try:
            termo = limpar_rotulo(busca)
        except ValueError:
            raise HTTPException(status_code=422, detail="Informe um item ou lote válido para a busca.") from None
        if not termo:
            raise HTTPException(status_code=422, detail="Informe um item ou lote para a busca.")
        consulta = consulta.where(or_(
            Medicamento.nome.icontains(termo, autoescape=True),
            Lote.numero_lote.icontains(termo, autoescape=True),
        ))
    return consulta


@estoque_route.get("/lotes", response_model=PaginaLotesSchema)
def listar_lotes_estoque(
    grupo: GrupoItem | None = None,
    busca: BuscaEstoque = None,
    limite: LimiteListagem = 20,
    antes_id: CursorEstoque = None,
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(pegar_usuario_atual),
):
    consulta = (
        select(Lote, Medicamento)
        .join(Medicamento, Medicamento.id == Lote.medicamento_id)
        .options(_colunas_item_listagem)
    )
    consulta = _filtrar_listagem(consulta, grupo, busca)
    if antes_id is not None:
        consulta = consulta.where(Lote.id < antes_id)
    try:
        registros = session.execute(consulta.order_by(Lote.id.desc()).limit(limite + 1)).all()
        pagina = registros[:limite]
        return {
            "itens": [
                {**_lote_para_resposta(lote), "item": item}
                for lote, item in pagina
            ],
            "proximo_antes_id": pagina[-1][0].id if len(registros) > limite else None,
        }
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(status_code=503, detail="Não foi possível consultar os lotes.")


@estoque_route.post(
    "/medicamentos/{medicamento_id}/lotes",
    status_code=201
)
@estoque_route.post("/itens/{medicamento_id}/lotes", status_code=201)
def cadastrar_lote(
    dados: LoteSchema,
    medicamento_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_farmaceutico)
):
    medicamento = (
        session.query(Medicamento)
        .filter(Medicamento.id == medicamento_id)
        .with_for_update(read=True, key_share=True)
        .first()
    )

    if medicamento is None:
        raise HTTPException(
            status_code=404,
            detail="Item não encontrado."
        )

    if dados.data_validade is None:
        if medicamento.grupo == "medicamento":
            raise HTTPException(status_code=422, detail="Informe a validade do medicamento.")
        validade = None
    else:
        if dados.data_validade <= _agora_hospital().date():
            raise HTTPException(status_code=422, detail="Informe uma data de validade futura.")
        validade = datetime.combine(dados.data_validade, time.min)

    novo_lote = Lote(
        medicamento_id=medicamento_id,
        numero_lote=dados.numero_lote,
        data_validade=validade,
        quantidade=0
    )

    try:
        session.add(novo_lote)
        session.flush()
        resposta = _lote_para_resposta(novo_lote)
        session.commit()

    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail=(
                "Conflito no cadastro: lote repetido ou "
                "vínculo inválido com o item."
            )
        )

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível cadastrar o lote. Tente novamente."
        )

    return resposta



@estoque_route.get("/medicamentos/{medicamento_id}/lotes")
@estoque_route.get("/itens/{medicamento_id}/lotes")
def listar_lotes(
    medicamento_id: int = Path(ge=1),
    limite: int = Query(default=20, ge=1, le=100),
    inicio: int = Query(default=0, ge=0),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(pegar_usuario_atual),
    vence_em_dias: int | None = Query(default=None, ge=0, le=365),
    somente_com_saldo: bool = Query(default=False)
):
    try:
        medicamento = session.get(Medicamento, medicamento_id)

        if medicamento is None:
            raise HTTPException(
                status_code=404,
                detail="Item não encontrado."
            )

        consulta = session.query(Lote).filter(
            Lote.medicamento_id == medicamento_id
        )

        if vence_em_dias is not None:
            hoje = _agora_hospital().date()
            inicio_hoje = datetime.combine(hoje, time.min)

            fim_exclusivo = inicio_hoje + timedelta(
                days=vence_em_dias + 1
            )

            consulta = consulta.filter(
                Lote.data_validade >= inicio_hoje,
                Lote.data_validade < fim_exclusivo
            )

        if somente_com_saldo:
            consulta = consulta.filter(Lote.quantidade > 0)

        lotes = (
            consulta
            .order_by(Lote.data_validade.is_(None), Lote.data_validade, Lote.id)
            .offset(inicio)
            .limit(limite)
            .all()
        )

        return [_lote_para_resposta(lote) for lote in lotes]

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar os lotes."
        )


def _fuso_hospital():
    try:
        return ZoneInfo("America/Sao_Paulo")
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=503, detail="Configuração de horário indisponível.")


def _agora_hospital():
    return datetime.now(_fuso_hospital())


def _consulta_movimentacoes():
    return select(Movimentacao, LocalDestino.nome).outerjoin(
        LocalDestino, LocalDestino.id == Movimentacao.local_destino_id
    )


def _movimentacao_para_resposta(movimentacao, nome_destino):
    return {
        "id": movimentacao.id,
        "lote_id": movimentacao.lote_id,
        "medicamento_id": movimentacao.medicamento_id,
        "usuario_id": movimentacao.usuario_id,
        "chave_operacao": movimentacao.chave_operacao,
        "tipo_movimentacao": movimentacao.tipo_movimentacao,
        "quantidade": movimentacao.quantidade,
        "descricao": movimentacao.descricao,
        "data_movimentacao": movimentacao.data_movimentacao.isoformat() + "Z",
        "local_destino_id": movimentacao.local_destino_id,
        "local_destino": nome_destino,
    }


def _resposta_da_operacao(movimentacao, nome_destino, lote):
    resposta = _movimentacao_para_resposta(movimentacao, nome_destino)
    if movimentacao.tipo_movimentacao == "saida":
        dia_da_saida = (
            movimentacao.data_movimentacao.replace(tzinfo=timezone.utc)
            .astimezone(_fuso_hospital())
            .date()
        )
        vence_hoje = lote.data_validade and lote.data_validade.date() == dia_da_saida
        resposta["aviso"] = "Este lote vence hoje." if vence_hoje else None
    return resposta


def _reenvio(session, chave, dados, lote_id, usuario_id, destino_id):
    registro = session.execute(
        _consulta_movimentacoes().where(Movimentacao.chave_operacao == chave)
    ).one_or_none()
    if registro is None:
        return None

    existente, nome_destino = registro
    if (
        existente.lote_id != lote_id
        or existente.usuario_id != usuario_id
        or existente.tipo_movimentacao != dados.tipo_movimentacao
        or existente.quantidade != dados.quantidade
        or existente.descricao != dados.descricao
        or existente.local_destino_id != destino_id
    ):
        raise HTTPException(status_code=409, detail="Chave de operação já utilizada com outros dados.")

    lote = session.get(Lote, lote_id)
    return _resposta_da_operacao(existente, nome_destino, lote)


def _registrar_movimentacao(dados, response, lote_id, session, usuario_id):
    chave = str(dados.chave_operacao)
    saida = isinstance(dados, SaidaEstoqueSchema)
    destino_id = dados.local_destino_id if saida else None

    try:
        resposta = _reenvio(session, chave, dados, lote_id, usuario_id, destino_id)
        if resposta is not None:
            response.status_code = 200
            return resposta

        # FOR NO KEY UPDATE serializa a alteração de saldo de um mesmo lote no PostgreSQL.
        lote = session.scalar(select(Lote).where(Lote.id == lote_id).with_for_update(key_share=True))
        if lote is None:
            raise HTTPException(status_code=404, detail="Lote não encontrado.")

        # Outra requisição pode ter gravado a operação enquanto esperávamos o lote.
        resposta = _reenvio(session, chave, dados, lote_id, usuario_id, destino_id)
        if resposta is not None:
            response.status_code = 200
            return resposta

        nome_destino = None
        if saida:
            destino_ativo = select(LocalDestino.nome).where(
                LocalDestino.id == destino_id, LocalDestino.ativo.is_(True)
            )
            nome_destino = session.scalar(destino_ativo.with_for_update(read=True))
            if nome_destino is None:
                raise HTTPException(status_code=422, detail="Selecione um local de destino ativo.")

        altera_lote = session.query(Lote).filter(
            Lote.id == lote_id, Lote.medicamento_id == lote.medicamento_id
        )
        if saida:
            if lote.data_validade is None and session.scalar(
                select(Medicamento.grupo).where(Medicamento.id == lote.medicamento_id)
            ) != "material":
                raise HTTPException(status_code=409, detail="Lote de medicamento sem validade cadastrada.")
            agora = _agora_hospital()
            hoje = datetime.combine(agora.date(), time.min)
            if lote.data_validade is not None and lote.data_validade < hoje:
                raise HTTPException(status_code=409, detail="Lote vencido. Saída bloqueada.")
            altera_lote = altera_lote.filter(
                Lote.data_validade == lote.data_validade,
                or_(Lote.data_validade.is_(None), Lote.data_validade >= hoje),
                Lote.quantidade >= dados.quantidade,
                destino_ativo.exists(),
            )
            saldo = Lote.quantidade - dados.quantidade
        else:
            altera_lote = altera_lote.filter(Lote.quantidade <= SALDO_MAXIMO - dados.quantidade)
            saldo = Lote.quantidade + dados.quantidade

        if altera_lote.update({Lote.quantidade: saldo}, synchronize_session=False) != 1:
            resposta = _reenvio(session, chave, dados, lote_id, usuario_id, destino_id)
            if resposta is not None:
                response.status_code = 200
                return resposta
            raise HTTPException(
                status_code=409,
                detail="Saldo, validade ou destino impedem a movimentação. Consulte o lote.",
            )

        instante = datetime.now(timezone.utc)
        if saida:
            agora = _agora_hospital()
            if lote.data_validade is not None and lote.data_validade.date() < agora.date():
                raise HTTPException(status_code=409, detail="Lote vencido. Saída bloqueada.")
            instante = agora.astimezone(timezone.utc)

        movimento = Movimentacao(
            medicamento_id=lote.medicamento_id,
            lote_id=lote.id,
            usuario_id=usuario_id,
            chave_operacao=chave,
            tipo_movimentacao=dados.tipo_movimentacao,
            quantidade=dados.quantidade,
            data_movimentacao=instante.replace(tzinfo=None),
            descricao=dados.descricao,
            local_destino_id=destino_id,
        )
        session.add(movimento)
        session.flush()
        resposta = _resposta_da_operacao(movimento, nome_destino, lote)
        session.commit()
        return resposta

    except HTTPException:
        session.rollback()
        raise
    except IntegrityError:
        session.rollback()
        try:
            resposta = _reenvio(session, chave, dados, lote_id, usuario_id, destino_id)
        except SQLAlchemyError:
            session.rollback()
            raise HTTPException(status_code=503, detail="Estoque indisponível.")
        if resposta is not None:
            response.status_code = 200
            return resposta
        raise HTTPException(status_code=409, detail="Conflito ao registrar a movimentação.")
    except OperationalError:
        session.rollback()
        raise HTTPException(status_code=503, detail="Estoque indisponível.")
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(status_code=500, detail="Não foi possível registrar a movimentação.")


@estoque_route.post(
    "/lotes/{lote_id}/entradas",
    status_code=201,
    responses={200: {"description": "Entrada já registrada anteriormente"}},
)
def registrar_entrada(
    dados: EntradaEstoqueSchema,
    response: Response,
    lote_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_farmaceutico),
):
    return _registrar_movimentacao(dados, response, lote_id, session, usuario_atual.id)


@estoque_route.post(
    "/lotes/{lote_id}/saidas",
    status_code=201,
    responses={200: {"description": "Saída já registrada anteriormente"}},
)
def registrar_saida(
    dados: SaidaEstoqueSchema,
    response: Response,
    lote_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_registro_saida),
):
    return _registrar_movimentacao(dados, response, lote_id, session, usuario_atual.id)


@estoque_route.get("/movimentacoes", response_model=PaginaMovimentacoesSchema)
def listar_movimentacoes_estoque(
    tipo: Literal["entrada", "saida"],
    grupo: GrupoItem | None = None,
    busca: BuscaEstoque = None,
    limite: LimiteListagem = 20,
    antes_id: CursorEstoque = None,
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(pegar_usuario_atual),
):
    if tipo == "entrada":
        exigir_farmaceutico(usuario_atual)
    else:
        exigir_registro_saida(usuario_atual)

    consulta = (
        select(
            Movimentacao.id, Movimentacao.tipo_movimentacao, Movimentacao.quantidade,
            Movimentacao.data_movimentacao, Lote.numero_lote,
            LocalDestino.nome.label("local_destino"), Medicamento,
        )
        .select_from(Movimentacao)
        .join(Lote, Lote.id == Movimentacao.lote_id)
        .join(Medicamento, Medicamento.id == Lote.medicamento_id)
        .outerjoin(LocalDestino, LocalDestino.id == Movimentacao.local_destino_id)
        .where(Movimentacao.tipo_movimentacao == tipo)
        .options(_colunas_item_listagem)
    )
    consulta = _filtrar_listagem(consulta, grupo, busca)
    if antes_id is not None:
        consulta = consulta.where(Movimentacao.id < antes_id)
    try:
        registros = session.execute(consulta.order_by(Movimentacao.id.desc()).limit(limite + 1)).all()
        pagina = registros[:limite]
        return {
            "itens": [
                {
                    "id": registro.id,
                    "tipo_movimentacao": registro.tipo_movimentacao,
                    "numero_lote": registro.numero_lote,
                    "quantidade": registro.quantidade,
                    "data_movimentacao": registro.data_movimentacao.replace(tzinfo=timezone.utc),
                    "local_destino": registro.local_destino,
                    "item": registro[-1],
                }
                for registro in pagina
            ],
            "proximo_antes_id": pagina[-1].id if len(registros) > limite else None,
        }
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(status_code=503, detail="Não foi possível consultar as movimentações.")


@estoque_route.get("/lotes/{lote_id}/movimentacoes")
def listar_movimentacoes_lote(
    lote_id: int = Path(ge=1),
    limite: int = Query(default=20, ge=1, le=100),
    antes_id: int | None = Query(default=None, ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(pegar_usuario_atual)
):
    try:
        lote = session.get(Lote, lote_id)

        if lote is None:
            raise HTTPException(
                status_code=404,
                detail="Lote não encontrado."
            )

        consulta = _consulta_movimentacoes().where(
            Movimentacao.lote_id == lote_id
        )

        if antes_id is not None:
            consulta = consulta.where(
                Movimentacao.id < antes_id
            )

        registros = (
            session.execute(consulta.order_by(Movimentacao.id.desc()).limit(limite + 1)).all()
        )

        tem_mais = len(registros) > limite
        pagina = registros[:limite]

        return {
            "itens": [
                _movimentacao_para_resposta(movimento, nome_destino)
                for movimento, nome_destino in pagina
            ],
            "proximo_antes_id": (
                pagina[-1][0].id if tem_mais else None
            )
        }

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível consultar as movimentações."
        )

@estoque_route.get("/resumo")
def consultar_resumo_estoque(
    limite: int = Query(default=20, ge=1, le=100),
    apos_id: int | None = Query(default=None, ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(pegar_usuario_atual),
    grupo: Annotated[GrupoItem, Query()] = "medicamento",
):
    try:
        hoje = _agora_hospital().date()
        inicio_hoje = datetime.combine(hoje, time.min)
        inicio_amanha = inicio_hoje + timedelta(days=1)

        itens = (
            select(
                Medicamento.id,
                Medicamento.nome,
                Medicamento.grupo,
                Medicamento.categoria_id,
                Medicamento.dosagem,
                Medicamento.unidade_dosagem,
                Medicamento.unidade_controle,
            )
            .where(Medicamento.grupo == grupo)
        )
        if apos_id is not None:
            itens = itens.where(Medicamento.id > apos_id)
        pagina_itens = itens.order_by(Medicamento.id).limit(limite + 1).subquery()

        consulta = (
            select(
                pagina_itens,
                func.coalesce(
                    func.sum(Lote.quantidade), 0
                ).label("quantidade_total"),
                func.coalesce(
                    func.sum(
                        case(
                            (Lote.data_validade < inicio_hoje, Lote.quantidade),
                            else_=0
                        )
                    ), 0
                ).label("quantidade_vencida"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                and_(
                                    Lote.data_validade >= inicio_hoje,
                                    Lote.data_validade < inicio_amanha
                                ),
                                Lote.quantidade
                            ),
                            else_=0
                        )
                    ), 0
                ).label("quantidade_vence_hoje")
            )
            .outerjoin(Lote, Lote.medicamento_id == pagina_itens.c.id)
            .group_by(*pagina_itens.c)
            .order_by(pagina_itens.c.id)
        )
        registros = session.execute(consulta).all()

        tem_mais = len(registros) > limite
        pagina = registros[:limite]

        return {
            "data_referencia": hoje.isoformat(),
            "itens": [
                {
                    "id": registro.id,
                    "nome": registro.nome,
                    "grupo": registro.grupo,
                    "categoria_id": registro.categoria_id,
                    "dosagem": registro.dosagem,
                    "unidade_dosagem": registro.unidade_dosagem,
                    "unidade_controle": registro.unidade_controle,
                    "quantidade_total": registro.quantidade_total,
                    "quantidade_vencida": registro.quantidade_vencida,
                    "quantidade_nao_vencida": (
                        registro.quantidade_total - registro.quantidade_vencida
                    ),
                    "quantidade_vence_hoje": registro.quantidade_vence_hoje
                }
                for registro in pagina
            ],
            "proximo_apos_id": (
                pagina[-1].id if tem_mais else None
            )
        }

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível consultar o resumo do estoque."
        )
