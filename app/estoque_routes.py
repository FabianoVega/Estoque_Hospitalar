from fastapi import APIRouter,Depends, HTTPException, Query, Path, Response

from app.dependences import pegar_sessao, validar_token, pegar_usuario_atual,exigir_farmaceutico, exigir_registro_saida
from app.schemas import MedicamentoSchema, LoteSchema, EntradaEstoqueSchema, SaidaEstoqueSchema
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError, OperationalError
from database.model import Medicamento, Usuario, Lote, Movimentacao
from datetime import datetime, time, timezone,timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy import and_, case, func

estoque_route = APIRouter(prefix="/estoque", tags=["estoque"])

@estoque_route.get("/medicamentos")
def get_medicamentos(
    usuario_atual: Usuario = Depends(pegar_usuario_atual),
    session: Session = Depends(pegar_sessao),
    limite: int = Query(default=20, ge=1, le=100),
    inicio: int = Query(default=0, ge=0),
    nome: str | None = Query(default=None, min_length=1, max_length=100)
):
    try:
        consulta = session.query(
            Medicamento,
            session.query(Lote.id).filter(
                Lote.medicamento_id == Medicamento.id
            ).exists().label("possui_lotes"),
            session.query(Movimentacao.id).filter(
                Movimentacao.medicamento_id == Medicamento.id
            ).exists().label("possui_movimentacoes")
        )

        if nome is not None:
            termo = nome.strip()

            if not termo:
                raise HTTPException(
                    status_code=422,
                    detail="Informe um nome com pelo menos um caractere."
                )

            consulta = consulta.filter(
                Medicamento.nome.icontains(termo, autoescape=True)
            )

        medicamentos = (
            consulta
            .order_by(Medicamento.id)
            .offset(inicio)
            .limit(limite)
            .all()
        )

        return [
            {
                "id": medicamento.id,
                "nome": medicamento.nome,
                "descricao": medicamento.descricao,
                "dosagem": medicamento.dosagem,
                "unidade_dosagem": medicamento.unidade_dosagem,
                "possui_lotes": possui_lotes,
                "possui_movimentacoes": possui_movimentacoes
            }
            for medicamento, possui_lotes, possui_movimentacoes
            in medicamentos
        ]

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar os medicamentos."
        )

@estoque_route.get("/medicamentos/{medicamento_id}")
async def ler_medicamento(
    medicamento_id: int = Path(ge=1),
    usuario_atual: Usuario=Depends(pegar_usuario_atual),
    session: Session = Depends(pegar_sessao)
    ):
    medicamento= (session.query(Medicamento)
        .filter(Medicamento.id==medicamento_id)
        .first())
    if medicamento is None:
        raise HTTPException(
            status_code=404, detail="Medicamento não encontrado"
        )
    return {
        "id":medicamento.id,
        "nome":medicamento.nome,
        "descricao":medicamento.descricao,
        "dosagem":medicamento.dosagem,
        "unidade_dosagem":medicamento.unidade_dosagem
    }

@estoque_route.post("/adicionar_medicamento", status_code=201)
async def adicionar_medicamento(medicamento: MedicamentoSchema, session: Session = Depends(pegar_sessao), usuario_atual: Usuario = Depends(exigir_farmaceutico)):
    medicamento_existente = (session.query(Medicamento).filter(Medicamento.nome == medicamento.nome, Medicamento.dosagem == medicamento.dosagem).first())
    if medicamento_existente:
        raise HTTPException(
            status_code=409,
            detail="Medicamento já existe no estoque com essa dosagem"
        )
    else:
        novo_medicamento = Medicamento(nome=medicamento.nome, descricao=medicamento.descricao, dosagem=medicamento.dosagem, unidade_dosagem=medicamento.unidade_dosagem)
        try:
            session.add(novo_medicamento)
            session.commit()
        except IntegrityError:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="Não foi possível cadastrar: conflito nos dados do medicamento."
            )
        session.refresh(novo_medicamento)

        return{
            "id":novo_medicamento.id,
            "nome":novo_medicamento.nome,
            "descricao":novo_medicamento.descricao,
            "dosagem":novo_medicamento.dosagem,
            "unidade_dosagem":novo_medicamento.unidade_dosagem
        }

@estoque_route.put("/medicamentos/{medicamento_id}")
def editar_medicamento(
    dados: MedicamentoSchema,
    medicamento_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_farmaceutico)
):
    medicamento = (
        session.query(Medicamento)
        .filter(Medicamento.id == medicamento_id)
        .first()
    )

    if medicamento is None:
        raise HTTPException(
            status_code=404,
            detail="Medicamento não encontrado"
        )

    novos_dados = {
        "nome": dados.nome,
        "descricao": dados.descricao,
        "dosagem": dados.dosagem,
        "unidade_dosagem": dados.unidade_dosagem
    }

    muda_identidade = (
        medicamento.nome != dados.nome
        or medicamento.dosagem != dados.dosagem
        or medicamento.unidade_dosagem != dados.unidade_dosagem
    )

    consulta = session.query(Medicamento).filter(
        Medicamento.id == medicamento_id,
        Medicamento.nome == medicamento.nome,
        Medicamento.descricao == medicamento.descricao,
        Medicamento.dosagem == medicamento.dosagem,
        Medicamento.unidade_dosagem == medicamento.unidade_dosagem,

        # Qualquer movimentação bloqueia toda edição.
        ~session.query(Movimentacao).filter(
            Movimentacao.medicamento_id == medicamento_id
        ).exists()
    )

    if muda_identidade:
        # Mesmo sem movimentação, um lote já vincula a identidade.
        consulta = consulta.filter(
            ~session.query(Lote).filter(
                Lote.medicamento_id == medicamento_id
            ).exists()
        )

    try:
        alterados = consulta.update(
            novos_dados,
            synchronize_session=False
        )

        if alterados != 1:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail=(
                    "Cadastro alterado durante a operação ou mudança "
                    "de identidade bloqueada por lotes/movimentações. "
                    "Consulte novamente."
                )
            )

        session.commit()

    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não foi possível editar: conflito nos dados do medicamento."
        )

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível salvar o medicamento. Tente novamente."
        )

    return {"id": medicamento_id, **novos_dados} 

@estoque_route.delete("/medicamentos/{medicamento_id}", status_code=204)
def excluir_medicamento(
    medicamento_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_farmaceutico)
):
    medicamento = (
        session.query(Medicamento)
        .filter(Medicamento.id == medicamento_id)
        .first()
    )

    if medicamento is None:
        raise HTTPException(
            status_code=404,
            detail="Medicamento não encontrado"
        )

    consulta = session.query(Medicamento).filter(
        Medicamento.id == medicamento_id,
        Medicamento.nome == medicamento.nome,
        Medicamento.descricao == medicamento.descricao,
        Medicamento.dosagem == medicamento.dosagem,
        Medicamento.unidade_dosagem == medicamento.unidade_dosagem,

        ~session.query(Lote).filter(
            Lote.medicamento_id == medicamento_id
        ).exists(),

        ~session.query(Movimentacao).filter(
            Movimentacao.medicamento_id == medicamento_id
        ).exists()
    )

    try:
        excluidos = consulta.delete(synchronize_session=False)

        if excluidos != 1:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail=(
                    "Medicamento possui lotes/movimentações ou o cadastro "
                    "mudou durante a operação. Consulte novamente."
                )
            )

        session.commit()

    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não foi possível excluir: existem vínculos no banco."
        )

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível excluir o medicamento. Tente novamente."
        )

    return Response(status_code=204)



def _lote_para_resposta(lote: Lote):
    return {
        "id": lote.id,
        "medicamento_id": lote.medicamento_id,
        "numero_lote": lote.numero_lote,
        "data_validade": lote.data_validade.date().isoformat(),
        "quantidade": lote.quantidade
    }


@estoque_route.post(
    "/medicamentos/{medicamento_id}/lotes",
    status_code=201
)
def cadastrar_lote(
    dados: LoteSchema,
    medicamento_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_farmaceutico)
):
    medicamento = (
        session.query(Medicamento)
        .filter(Medicamento.id == medicamento_id)
        .first()
    )

    if medicamento is None:
        raise HTTPException(
            status_code=404,
            detail="Medicamento não encontrado"
        )

    existente = session.query(Lote).filter(
        Lote.medicamento_id == medicamento_id,
        Lote.numero_lote == dados.numero_lote
    ).first()

    if existente is not None:
        raise HTTPException(
            status_code=409,
            detail="Esse lote já está cadastrado para o medicamento"
        )

    novo_lote = Lote(
        medicamento_id=medicamento_id,
        numero_lote=dados.numero_lote,
        data_validade=datetime.combine(dados.data_validade, time.min),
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
                "vínculo inválido com o medicamento."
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
                detail="Medicamento não encontrado"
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
            .order_by(Lote.data_validade, Lote.id)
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


def _movimentacao_para_resposta(movimentacao):
    return {
        "id": movimentacao.id,
        "lote_id": movimentacao.lote_id,
        "medicamento_id": movimentacao.medicamento_id,
        "usuario_id": movimentacao.usuario_id,
        "chave_operacao": movimentacao.chave_operacao,
        "tipo_movimentacao": movimentacao.tipo_movimentacao,
        "quantidade": movimentacao.quantidade,
        "descricao": movimentacao.descricao,
        "data_movimentacao": movimentacao.data_movimentacao.isoformat() + "Z"
    }


def _validar_reenvio_entrada(existente, dados, lote_id, usuario_id):
    mesma_operacao = (
        existente.lote_id == lote_id
        and existente.usuario_id == usuario_id
        and existente.tipo_movimentacao == "entrada"
        and existente.quantidade == dados.quantidade
        and existente.descricao == dados.descricao
    )

    if not mesma_operacao:
        raise HTTPException(
            status_code=409,
            detail="Chave de operação já utilizada com outros dados."
        )

    return _movimentacao_para_resposta(existente)


@estoque_route.post(
    "/lotes/{lote_id}/entradas",
    status_code=201,
    responses={200: {"description": "Entrada já registrada anteriormente"}}
)
def registrar_entrada(
    dados: EntradaEstoqueSchema,
    response: Response,
    lote_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_farmaceutico)
):
    chave = str(dados.chave_operacao)
    usuario_id = usuario_atual.id

    try:
        existente = session.query(Movimentacao).filter(
            Movimentacao.chave_operacao == chave
        ).first()

        if existente is not None:
            resposta = _validar_reenvio_entrada(
                existente, dados, lote_id, usuario_id
            )
            response.status_code = 200
            return resposta

        lote = session.query(Lote).filter(
            Lote.id == lote_id
        ).first()

        if lote is None:
            raise HTTPException(
                status_code=404,
                detail="Lote não encontrado."
            )

        nova_entrada = Movimentacao(
            medicamento_id=lote.medicamento_id,
            lote_id=lote.id,
            usuario_id=usuario_id,
            chave_operacao=chave,
            tipo_movimentacao="entrada",
            quantidade=dados.quantidade,
            data_movimentacao=datetime.now(timezone.utc).replace(tzinfo=None),
            descricao=dados.descricao
        )

        session.add(nova_entrada)
        session.flush()

        alterados = session.query(Lote).filter(
            Lote.id == lote_id,
            Lote.medicamento_id == lote.medicamento_id,
            Lote.quantidade <= 9_223_372_036_854_775_807 - dados.quantidade
        ).update(
            {Lote.quantidade: Lote.quantidade + dados.quantidade},
            synchronize_session=False
        )

        if alterados != 1:
            raise HTTPException(
                status_code=409,
                detail="Entrada bloqueada: lote alterado ou limite de saldo excedido."
            )

        resposta = _movimentacao_para_resposta(nova_entrada)
        session.commit()
        return resposta

    except HTTPException:
        session.rollback()
        raise

    except IntegrityError:
        session.rollback()

        try:
            existente = session.query(Movimentacao).filter(
                Movimentacao.chave_operacao == chave
            ).first()

            if existente is not None:
                resposta = _validar_reenvio_entrada(
                    existente, dados, lote_id, usuario_id
                )
                response.status_code = 200
                return resposta

        except SQLAlchemyError:
            session.rollback()
            raise HTTPException(
                status_code=503,
                detail="Estoque indisponível. Reenvie usando a mesma chave."
            )

        raise HTTPException(
            status_code=409,
            detail="Conflito ao registrar a entrada. Consulte os dados e tente novamente."
        )

    except OperationalError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Estoque indisponível. Reenvie usando a mesma chave."
        )

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível registrar a entrada."
        )

def _fuso_hospital():
    try:
        return ZoneInfo("America/Sao_Paulo")
    except ZoneInfoNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Configuração de horário indisponível. Saída não realizada."
        )


def _agora_hospital():
    return datetime.now(_fuso_hospital())


def _saida_para_resposta(movimentacao, lote):
    resposta = _movimentacao_para_resposta(movimentacao)

    dia_da_saida = (
        movimentacao.data_movimentacao
        .replace(tzinfo=timezone.utc)
        .astimezone(_fuso_hospital())
        .date()
    )

    resposta["aviso"] = (
        "Este lote vence hoje."
        if lote.data_validade.date() == dia_da_saida
        else None
    )

    return resposta


def _validar_reenvio_saida(existente, dados, lote_id, usuario_id, session):
    mesma_operacao = (
        existente.lote_id == lote_id
        and existente.usuario_id == usuario_id
        and existente.tipo_movimentacao == "saida"
        and existente.quantidade == dados.quantidade
        and existente.descricao == dados.descricao
    )

    if not mesma_operacao:
        raise HTTPException(
            status_code=409,
            detail="Chave de operação já utilizada com outros dados."
        )

    lote = session.get(Lote, existente.lote_id)

    if lote is None:
        raise HTTPException(
            status_code=409,
            detail="Lote da movimentação indisponível."
        )

    return _saida_para_resposta(existente, lote)


@estoque_route.post(
    "/lotes/{lote_id}/saidas",
    status_code=201,
    responses={200: {"description": "Saída já registrada anteriormente"}}
)
def registrar_saida(
    dados: SaidaEstoqueSchema,
    response: Response,
    lote_id: int = Path(ge=1),
    session: Session = Depends(pegar_sessao),
    usuario_atual: Usuario = Depends(exigir_registro_saida)
):
    chave = str(dados.chave_operacao)
    usuario_id = usuario_atual.id

    try:
        existente = session.query(Movimentacao).filter(
            Movimentacao.chave_operacao == chave
        ).first()

        if existente is not None:
            resposta = _validar_reenvio_saida(
                existente, dados, lote_id, usuario_id, session
            )
            response.status_code = 200
            return resposta

        lote = session.get(Lote, lote_id)

        if lote is None:
            raise HTTPException(
                status_code=404,
                detail="Lote não encontrado."
            )

        agora = _agora_hospital()

        if lote.data_validade.date() < agora.date():
            raise HTTPException(
                status_code=409,
                detail="Lote vencido. Saída bloqueada."
            )

        nova_saida = Movimentacao(
            medicamento_id=lote.medicamento_id,
            lote_id=lote.id,
            usuario_id=usuario_id,
            chave_operacao=chave,
            tipo_movimentacao="saida",
            quantidade=dados.quantidade,
            data_movimentacao=agora.astimezone(timezone.utc).replace(tzinfo=None),
            descricao=dados.descricao
        )

        session.add(nova_saida)
        session.flush()

        # A gravação pode ter esperado outra transação: confira o dia novamente.
        agora = _agora_hospital()

        nova_saida.data_movimentacao = (
            agora.astimezone(timezone.utc).replace(tzinfo=None)
        )

        alterados = session.query(Lote).filter(
            Lote.id == lote_id,
            Lote.medicamento_id == lote.medicamento_id,
            Lote.data_validade == lote.data_validade,
            Lote.data_validade >= datetime.combine(agora.date(), time.min),
            Lote.quantidade >= dados.quantidade
        ).update(
            {Lote.quantidade: Lote.quantidade - dados.quantidade},
            synchronize_session=False
        )

        if alterados != 1:
            raise HTTPException(
                status_code=409,
                detail="Saldo insuficiente, lote vencido ou cadastro alterado. Consulte o lote."
            )

        resposta = _saida_para_resposta(nova_saida, lote)
        session.commit()
        return resposta

    except HTTPException:
        session.rollback()
        raise

    except IntegrityError:
        session.rollback()

        try:
            existente = session.query(Movimentacao).filter(
                Movimentacao.chave_operacao == chave
            ).first()

            if existente is not None:
                resposta = _validar_reenvio_saida(
                    existente, dados, lote_id, usuario_id, session
                )
                response.status_code = 200
                return resposta

        except SQLAlchemyError:
            session.rollback()
            raise HTTPException(
                status_code=503,
                detail="Estoque indisponível. Reenvie usando a mesma chave."
            )

        raise HTTPException(
            status_code=409,
            detail="Conflito ao registrar a saída. Consulte os dados e tente novamente."
        )

    except OperationalError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Estoque indisponível. Reenvie usando a mesma chave."
        )

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível registrar a saída."
        )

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

        consulta = session.query(Movimentacao).filter(
            Movimentacao.lote_id == lote_id
        )

        if antes_id is not None:
            consulta = consulta.filter(
                Movimentacao.id < antes_id
            )

        registros = (
            consulta
            .order_by(Movimentacao.id.desc())
            .limit(limite + 1)
            .all()
        )

        tem_mais = len(registros) > limite
        pagina = registros[:limite]

        return {
            "itens": [
                _movimentacao_para_resposta(registro)
                for registro in pagina
            ],
            "proximo_antes_id": (
                pagina[-1].id if tem_mais else None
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
    usuario_atual: Usuario = Depends(pegar_usuario_atual)
):
    try:
        hoje = _agora_hospital().date()
        inicio_hoje = datetime.combine(hoje, time.min)
        inicio_amanha = inicio_hoje + timedelta(days=1)

        consulta = (
            session.query(
                Medicamento.id,
                Medicamento.nome,
                Medicamento.dosagem,
                Medicamento.unidade_dosagem,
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
            .outerjoin(Lote, Lote.medicamento_id == Medicamento.id)
            .group_by(
                Medicamento.id,
                Medicamento.nome,
                Medicamento.dosagem,
                Medicamento.unidade_dosagem
            )
        )

        if apos_id is not None:
            consulta = consulta.filter(Medicamento.id > apos_id)

        registros = (
            consulta
            .order_by(Medicamento.id)
            .limit(limite + 1)
            .all()
        )

        tem_mais = len(registros) > limite
        pagina = registros[:limite]

        return {
            "data_referencia": hoje.isoformat(),
            "itens": [
                {
                    "id": registro.id,
                    "nome": registro.nome,
                    "dosagem": registro.dosagem,
                    "unidade_dosagem": registro.unidade_dosagem,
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