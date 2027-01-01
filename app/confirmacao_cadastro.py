import hmac
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert as inserir_postgres
from sqlalchemy.dialects.sqlite import insert as inserir_sqlite
from sqlalchemy.orm import Session

from app.security import validar_chave_jwt
from database.model import ConfirmacaoCadastro, Usuario


VALIDADE_MINUTOS = 10
SEGUNDOS_REENVIO = 60
JANELA_ENVIO = timedelta(minutes=15)
MAX_ENVIOS = 3
MAX_TENTATIVAS = 5


def agora_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _mac(finalidade: str, email: str, valor: str) -> str:
    mensagem = f"cadastro-email\x00{finalidade}\x00{email}\x00{valor}".encode("utf-8")
    return hmac.digest(validar_chave_jwt().encode("utf-8"), mensagem, "sha256").hex()


def solicitar_codigo(session: Session, email: str, desafio_anterior: str | None):
    agora = agora_utc()
    inicio_janela = agora - JANELA_ENVIO
    registro = ConfirmacaoCadastro
    novo_desafio = secrets.token_urlsafe(24)

    # Devolve um desafio com o mesmo formato mesmo quando a conta já existe.
    usuario = session.scalar(select(Usuario.id).where(func.lower(Usuario.email) == email))
    if usuario is not None:
        return desafio_anterior or novo_desafio, None

    session.execute(delete(registro).where(
        registro.expira_em <= agora, registro.criado_na_janela_em <= inicio_janela,
    ))
    codigo = f"{secrets.randbelow(1_000_000):06d}"
    dados = {
        "desafio": novo_desafio,
        "codigo_mac": _mac("codigo", email, novo_desafio + codigo),
        "comprovante_mac": None,
        "criado_na_janela_em": agora,
        "reenviar_apos": agora + timedelta(seconds=SEGUNDOS_REENVIO),
        "expira_em": agora + timedelta(minutes=VALIDADE_MINUTOS),
        "confirmado_em": None,
        "tentativas": 0,
        "envios": 1,
    }
    inserir = inserir_postgres if session.get_bind().dialect.name == "postgresql" else inserir_sqlite
    janela_venceu = registro.criado_na_janela_em <= inicio_janela
    alteracao = {
        **dados,
        "criado_na_janela_em": case((janela_venceu, agora), else_=registro.criado_na_janela_em),
        "envios": case((janela_venceu, 1), else_=registro.envios + 1),
    }
    # Uma aba diferente não substitui um código válido nem um cadastro confirmado.
    comando = (
        inserir(registro).values(email=email, **dados)
        .on_conflict_do_update(
            index_elements=[registro.email],
            set_=alteracao,
            where=(
                (registro.reenviar_apos <= agora)
                & or_(janela_venceu, registro.envios < MAX_ENVIOS)
                & or_(
                    registro.expira_em <= agora,
                    (registro.desafio == desafio_anterior) & registro.confirmado_em.is_(None),
                )
            ),
        )
        .returning(registro.desafio)
    )
    reservado = session.scalar(comando)
    session.commit()
    if reservado is None:
        return desafio_anterior or novo_desafio, None
    return reservado, codigo


def confirmar_codigo(session: Session, email: str, desafio: str, codigo: str) -> str | None:
    agora = agora_utc()
    registro = ConfirmacaoCadastro
    desafio_disponivel = (
        registro.email == email,
        registro.desafio == desafio,
        registro.expira_em > agora,
        registro.tentativas < MAX_TENTATIVAS,
        registro.codigo_mac.is_not(None),
    )
    comprovante = secrets.token_urlsafe(32)
    confirmado = session.scalar(
        update(registro)
        .where(*desafio_disponivel, registro.codigo_mac == _mac("codigo", email, desafio + codigo))
        .values(
            codigo_mac=None,
            confirmado_em=agora,
            comprovante_mac=_mac("comprovante", email, comprovante),
            expira_em=agora + timedelta(minutes=VALIDADE_MINUTOS),
        )
        .returning(registro.email)
    )
    if confirmado is None:
        proxima_falha = registro.tentativas + 1
        session.execute(
            update(registro).where(*desafio_disponivel).values(
                tentativas=proxima_falha,
                codigo_mac=case((proxima_falha >= MAX_TENTATIVAS, None), else_=registro.codigo_mac),
            )
        )
    session.commit()
    return comprovante if confirmado is not None else None


def consumir_comprovante(session: Session, email: str, comprovante: str) -> datetime | None:
    """Consome a confirmação na mesma transação do cadastro da conta."""
    registro = ConfirmacaoCadastro
    return session.scalar(
        delete(registro)
        .where(
            registro.email == email,
            registro.comprovante_mac == _mac("comprovante", email, comprovante),
            registro.expira_em > agora_utc(),
            registro.confirmado_em.is_not(None),
        )
        .returning(registro.confirmado_em)
    )
