import logging
import os
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage

from email_validator import validate_email


logger = logging.getLogger(__name__)


def _ler_opcao(nome: str, padrao: str) -> bool:
    valor = os.getenv(nome, padrao)
    if valor not in ("0", "1"):
        raise RuntimeError(f"{nome} deve ser 0 ou 1.")
    return valor == "1"


def confirmacao_email_habilitada() -> bool:
    return _ler_opcao("CADASTRO_CONFIRMAR_EMAIL", "0")


@dataclass(frozen=True)
class ConfiguracaoSMTP:
    host: str
    porta: int
    remetente: str
    usar_tls: bool
    usuario: str
    senha: str = field(repr=False)


def carregar_configuracao_smtp() -> ConfiguracaoSMTP:
    host = os.getenv("SMTP_HOST", "").strip()
    usuario = os.getenv("SMTP_USUARIO", "")
    senha = os.getenv("SMTP_SENHA", "")
    usar_tls = _ler_opcao("SMTP_TLS", "1")
    if not host or bool(usuario) != bool(senha):
        raise RuntimeError("Configure SMTP_HOST e, se necessário, o par SMTP_USUARIO e SMTP_SENHA.")
    if not usar_tls and (host not in ("127.0.0.1", "::1", "localhost") or usuario):
        raise RuntimeError("SMTP sem TLS é permitido somente para a caixa local sem autenticação.")
    try:
        porta = int(os.getenv("SMTP_PORT", "587"))
        remetente = validate_email(
            os.getenv("SMTP_REMETENTE", ""), check_deliverability=False,
        ).normalized
    except ValueError:
        raise RuntimeError("Configure SMTP_PORT e SMTP_REMETENTE com valores válidos.") from None
    if not 1 <= porta <= 65535:
        raise RuntimeError("SMTP_PORT deve estar entre 1 e 65535.")
    return ConfiguracaoSMTP(host, porta, remetente, usar_tls, usuario, senha)


def enviar_codigo_cadastro(config: ConfiguracaoSMTP, destinatario: str, codigo: str, minutos: int):
    mensagem = EmailMessage()
    mensagem["From"] = config.remetente
    mensagem["To"] = destinatario
    mensagem["Subject"] = "Confirme seu e-mail no Estoque hospitalar"
    mensagem.set_content(
        f"Código de confirmação: {codigo}\n\n"
        f"Digite o código na aba do cadastro. Ele vale por {minutos} minutos.\n\n"
        "Se o cadastro não foi solicitado por você, descarte a mensagem.\n"
    )
    try:
        with smtplib.SMTP(config.host, config.porta, timeout=5) as servidor:
            if config.usar_tls:
                servidor.starttls(context=ssl.create_default_context())
            if config.usuario:
                servidor.login(config.usuario, config.senha)
            servidor.send_message(mensagem)
    except (OSError, ValueError) as erro:
        logger.warning("Falha no envio do código de cadastro (%s).", type(erro).__name__)
