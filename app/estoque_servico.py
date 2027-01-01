"""Consultas e transações de estoque compartilhadas pelos pontos de entrada."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session, aliased, load_only

from app.schemas import EntradaEstoqueSchema, EstornoEstoqueSchema, LoteSchema, SaidaEstoqueSchema, limpar_rotulo
from database.model import SALDO_MAXIMO, LocalDestino, Lote, Medicamento, Movimentacao


class ErroEstoque(Exception):
    def __init__(self, motivo: str, mensagem: str):
        super().__init__(mensagem)
        self.motivo = motivo


@dataclass(frozen=True)
class ResultadoMovimentacao:
    dados: dict
    repetida: bool = False


_colunas_item_listagem = load_only(
    Medicamento.id, Medicamento.nome, Medicamento.grupo, Medicamento.dosagem,
    Medicamento.unidade_dosagem, Medicamento.unidade_controle, Medicamento.especificacao,
)


def _lote_para_resposta(lote: Lote):
    return {
        "id": lote.id,
        "medicamento_id": lote.medicamento_id,
        "numero_lote": lote.numero_lote,
        "data_validade": lote.data_validade.date().isoformat() if lote.data_validade else None,
        "quantidade": lote.quantidade
    }


def _filtrar_listagem(consulta, grupo, busca):
    if grupo is not None:
        consulta = consulta.where(Medicamento.grupo == grupo)
    if busca is not None:
        try:
            termo = limpar_rotulo(busca)
        except ValueError:
            raise ErroEstoque("invalido", "Informe um item ou lote válido para a busca.") from None
        if not termo:
            raise ErroEstoque("invalido", "Informe um item ou lote para a busca.")
        consulta = consulta.where(or_(
            Medicamento.nome.icontains(termo, autoescape=True),
            Lote.numero_lote.icontains(termo, autoescape=True),
        ))
    return consulta


def listar_lotes_estoque(
    session: Session, grupo: str | None, busca: str | None, limite: int, antes_id: int | None,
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
        raise ErroEstoque("indisponivel", "Não foi possível consultar os lotes.")


def cadastrar_lote(session: Session, medicamento_id: int, dados: LoteSchema):
    medicamento = (
        session.query(Medicamento)
        .filter(Medicamento.id == medicamento_id)
        .with_for_update(read=True, key_share=True)
        .first()
    )

    if medicamento is None:
        raise ErroEstoque("nao_encontrado", "Item não encontrado."
        )

    if dados.data_validade is None:
        if medicamento.grupo == "medicamento":
            raise ErroEstoque("invalido", "Informe a validade do medicamento.")
        validade = None
    else:
        if dados.data_validade <= _agora_hospital().date():
            raise ErroEstoque("invalido", "Informe uma data de validade futura.")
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
        raise ErroEstoque("conflito", (
                "Conflito no cadastro: lote repetido ou "
                "vínculo inválido com o item."
            )
        )

    except SQLAlchemyError:
        session.rollback()
        raise ErroEstoque("falha", "Não foi possível cadastrar o lote. Tente novamente."
        )

    return resposta


def listar_lotes(
    session: Session, medicamento_id: int, limite: int, inicio: int,
    vence_em_dias: int | None, somente_com_saldo: bool,
):
    try:
        medicamento = session.get(Medicamento, medicamento_id)

        if medicamento is None:
            raise ErroEstoque("nao_encontrado", "Item não encontrado."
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
        raise ErroEstoque("indisponivel", "Não foi possível consultar os lotes."
        )


def _fuso_hospital():
    try:
        return ZoneInfo("America/Sao_Paulo")
    except ZoneInfoNotFoundError:
        raise ErroEstoque("indisponivel", "Configuração de horário indisponível.")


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
        "estorno_de_id": movimentacao.estorno_de_id,
    }


def _resposta_da_operacao(movimentacao, nome_destino, lote):
    resposta = _movimentacao_para_resposta(movimentacao, nome_destino)
    if movimentacao.tipo_movimentacao == "saida" and movimentacao.estorno_de_id is None:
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
        existente.estorno_de_id is not None
        or existente.lote_id != lote_id
        or existente.usuario_id != usuario_id
        or existente.tipo_movimentacao != dados.tipo_movimentacao
        or existente.quantidade != dados.quantidade
        or existente.descricao != dados.descricao
        or existente.local_destino_id != destino_id
    ):
        raise ErroEstoque("conflito", "Chave de operação já utilizada com outros dados.")

    lote = session.get(Lote, lote_id)
    return _resposta_da_operacao(existente, nome_destino, lote)


def _bloquear_lote(session: Session, lote_id: int) -> Lote:
    # FOR NO KEY UPDATE serializa ajustes no mesmo lote e permite os vínculos por chave estrangeira.
    lote = session.scalar(select(Lote).where(Lote.id == lote_id).with_for_update(key_share=True))
    if lote is None:
        raise ErroEstoque("nao_encontrado", "Lote não encontrado.")
    return lote


def _gravar_movimentacao(session: Session, movimento: Movimentacao, lote: Lote, nome_destino=None):
    session.add(movimento)
    session.flush()
    resposta = _resposta_da_operacao(movimento, nome_destino, lote)
    session.commit()
    return ResultadoMovimentacao(resposta)


def registrar_movimentacao(
    session: Session, lote_id: int, usuario_id: int, dados: EntradaEstoqueSchema | SaidaEstoqueSchema,
) -> ResultadoMovimentacao:
    chave = str(dados.chave_operacao)
    saida = isinstance(dados, SaidaEstoqueSchema)
    destino_id = dados.local_destino_id if saida else None

    try:
        resposta = _reenvio(session, chave, dados, lote_id, usuario_id, destino_id)
        if resposta is not None:
            return ResultadoMovimentacao(resposta, repetida=True)

        lote = _bloquear_lote(session, lote_id)

        # Outra requisição pode ter gravado a operação enquanto esperávamos o lote.
        resposta = _reenvio(session, chave, dados, lote_id, usuario_id, destino_id)
        if resposta is not None:
            return ResultadoMovimentacao(resposta, repetida=True)

        nome_destino = None
        if saida:
            destino_ativo = select(LocalDestino.nome).where(
                LocalDestino.id == destino_id, LocalDestino.ativo.is_(True)
            )
            nome_destino = session.scalar(destino_ativo.with_for_update(read=True))
            if nome_destino is None:
                raise ErroEstoque("invalido", "Selecione um local de destino ativo.")

        altera_lote = session.query(Lote).filter(
            Lote.id == lote_id, Lote.medicamento_id == lote.medicamento_id
        )
        if saida:
            if lote.data_validade is None and session.scalar(
                select(Medicamento.grupo).where(Medicamento.id == lote.medicamento_id)
            ) != "material":
                raise ErroEstoque("conflito", "Lote de medicamento sem validade cadastrada.")
            agora = _agora_hospital()
            hoje = datetime.combine(agora.date(), time.min)
            if lote.data_validade is not None and lote.data_validade < hoje:
                raise ErroEstoque("conflito", "Lote vencido. Saída bloqueada.")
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
                return ResultadoMovimentacao(resposta, repetida=True)
            raise ErroEstoque("conflito", "Saldo, validade ou destino impedem a movimentação. Consulte o lote.",
            )

        instante = datetime.now(timezone.utc)
        if saida:
            agora = _agora_hospital()
            if lote.data_validade is not None and lote.data_validade.date() < agora.date():
                raise ErroEstoque("conflito", "Lote vencido. Saída bloqueada.")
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
        return _gravar_movimentacao(session, movimento, lote, nome_destino)

    except ErroEstoque:
        session.rollback()
        raise
    except IntegrityError:
        session.rollback()
        try:
            resposta = _reenvio(session, chave, dados, lote_id, usuario_id, destino_id)
        except SQLAlchemyError:
            session.rollback()
            raise ErroEstoque("indisponivel", "Estoque indisponível.")
        if resposta is not None:
            return ResultadoMovimentacao(resposta, repetida=True)
        raise ErroEstoque("conflito", "Conflito ao registrar a movimentação.")
    except OperationalError:
        session.rollback()
        raise ErroEstoque("indisponivel", "Estoque indisponível.")
    except SQLAlchemyError:
        session.rollback()
        raise ErroEstoque("falha", "Não foi possível registrar a movimentação.")


def _reenvio_estorno(session: Session, original_id: int, usuario_id: int, dados: EstornoEstoqueSchema):
    existente = session.scalar(
        select(Movimentacao).where(Movimentacao.chave_operacao == str(dados.chave_operacao))
    )
    if existente is None:
        return None
    if (
        existente.estorno_de_id != original_id
        or existente.usuario_id != usuario_id
        or existente.descricao != dados.motivo
    ):
        raise ErroEstoque("conflito", "Chave de operação já utilizada com outros dados.")
    return ResultadoMovimentacao(_movimentacao_para_resposta(existente, None), repetida=True)


def _ja_estornada(session: Session, original_id: int) -> bool:
    return session.scalar(select(Movimentacao.id).where(Movimentacao.estorno_de_id == original_id)) is not None


def estornar_movimentacao(
    session: Session, original_id: int, usuario_id: int, dados: EstornoEstoqueSchema,
) -> ResultadoMovimentacao:
    try:
        repeticao = _reenvio_estorno(session, original_id, usuario_id, dados)
        if repeticao is not None:
            return repeticao

        original = session.get(Movimentacao, original_id)
        if original is None:
            raise ErroEstoque("nao_encontrado", "Movimentação não encontrada.")
        if original.estorno_de_id is not None:
            raise ErroEstoque("conflito", "Um estorno não pode ser estornado.")

        lote = _bloquear_lote(session, original.lote_id)
        repeticao = _reenvio_estorno(session, original_id, usuario_id, dados)
        if repeticao is not None:
            return repeticao
        if _ja_estornada(session, original_id):
            raise ErroEstoque("conflito", "Esta movimentação já foi estornada.")

        quantidade = original.quantidade
        # O estorno corrige o saldo do próprio lote e não representa uma nova distribuição.
        if original.tipo_movimentacao == "entrada":
            tipo = "saida"
            condicao = Lote.quantidade >= quantidade
            saldo = Lote.quantidade - quantidade
        else:
            tipo = "entrada"
            condicao = Lote.quantidade <= SALDO_MAXIMO - quantidade
            saldo = Lote.quantidade + quantidade

        alterado = session.execute(
            update(Lote).where(Lote.id == lote.id, condicao)
            .values(quantidade=saldo).execution_options(synchronize_session=False)
        )
        if alterado.rowcount != 1:
            raise ErroEstoque("conflito", "O saldo atual do lote impede este estorno.")

        movimento = Movimentacao(
            medicamento_id=original.medicamento_id,
            lote_id=lote.id,
            usuario_id=usuario_id,
            chave_operacao=str(dados.chave_operacao),
            tipo_movimentacao=tipo,
            quantidade=quantidade,
            data_movimentacao=datetime.now(timezone.utc).replace(tzinfo=None),
            descricao=dados.motivo,
            estorno_de_id=original_id,
        )
        return _gravar_movimentacao(session, movimento, lote)
    except ErroEstoque:
        session.rollback()
        raise
    except IntegrityError:
        session.rollback()
        try:
            repeticao = _reenvio_estorno(session, original_id, usuario_id, dados)
            if repeticao is not None:
                return repeticao
            if _ja_estornada(session, original_id):
                raise ErroEstoque("conflito", "Esta movimentação já foi estornada.")
        except SQLAlchemyError:
            session.rollback()
            raise ErroEstoque("indisponivel", "Estoque indisponível.") from None
        raise ErroEstoque("conflito", "Conflito ao registrar o estorno.") from None
    except OperationalError:
        session.rollback()
        raise ErroEstoque("indisponivel", "Estoque indisponível.") from None
    except SQLAlchemyError:
        session.rollback()
        raise ErroEstoque("falha", "Não foi possível registrar o estorno.") from None


def listar_movimentacoes_estoque(
    session: Session, tipo: str, grupo: str | None, busca: str | None,
    limite: int, antes_id: int | None,
):
    consulta = (
        select(
            Movimentacao.id, Movimentacao.tipo_movimentacao, Movimentacao.quantidade,
            Movimentacao.data_movimentacao, Lote.numero_lote,
            LocalDestino.nome.label("local_destino"), Movimentacao.estorno_de_id, Medicamento,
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
                    "estorno_de_id": registro.estorno_de_id,
                    "item": registro[-1],
                }
                for registro in pagina
            ],
            "proximo_antes_id": pagina[-1].id if len(registros) > limite else None,
        }
    except SQLAlchemyError:
        session.rollback()
        raise ErroEstoque("indisponivel", "Não foi possível consultar as movimentações.")


def listar_movimentacoes_lote(session: Session, lote_id: int, limite: int, antes_id: int | None):
    try:
        lote = session.get(Lote, lote_id)

        if lote is None:
            raise ErroEstoque("nao_encontrado", "Lote não encontrado."
            )

        estorno = aliased(Movimentacao)
        consulta = (
            _consulta_movimentacoes().add_columns(estorno.id)
            .outerjoin(estorno, estorno.estorno_de_id == Movimentacao.id)
            .where(Movimentacao.lote_id == lote_id)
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
                {**_movimentacao_para_resposta(movimento, nome_destino), "estorno_id": estorno_id}
                for movimento, nome_destino, estorno_id in pagina
            ],
            "proximo_antes_id": (
                pagina[-1][0].id if tem_mais else None
            )
        }

    except SQLAlchemyError:
        session.rollback()
        raise ErroEstoque("falha", "Não foi possível consultar as movimentações."
        )


def consultar_resumo_estoque(session: Session, limite: int, apos_id: int | None, grupo: str):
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
        raise ErroEstoque("falha", "Não foi possível consultar o resumo do estoque."
        )
