from datetime import datetime, timedelta, timezone
import os
from pathlib import Path

import bcrypt
import jwt
from dotenv import load_dotenv
from jwt import PyJWTError


load_dotenv(Path(__file__).resolve().parents[1] / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
TEMPO_EXPIRACAO_TOKEN = 30

# Hash bcrypt de uma senha fictícia, usado para uniformizar falhas de login.
HASH_FICTICIO = "$2b$12$wDOZCoLljG5O2wWlerwJxOyqOYu7bp6.vc2lnuOeeuJLbolXha262"


def validar_chave_jwt() -> str:
    if not SECRET_KEY or len(SECRET_KEY.strip().encode("utf-8")) < 32:
        raise RuntimeError("Configure SECRET_KEY com uma chave aleatória de pelo menos 32 bytes.")
    return SECRET_KEY


def criar_token(usuario_id: int) -> str:
    expiracao = datetime.now(timezone.utc) + timedelta(minutes=TEMPO_EXPIRACAO_TOKEN)
    payload = {"sub": str(usuario_id), "exp": expiracao}
    return jwt.encode(payload, validar_chave_jwt(), algorithm=ALGORITHM)


def _senha_em_bytes(senha: str) -> bytes:
    valor = senha.encode("utf-8")
    if not valor or len(valor) > 72 or b"\x00" in valor:
        raise ValueError("Senha inválida para bcrypt.")
    return valor


def gerar_hash(senha: str) -> str:
    """Gera um hash bcrypt com salt aleatório."""
    return bcrypt.hashpw(_senha_em_bytes(senha), bcrypt.gensalt(rounds=12)).decode("ascii")


def verificar_senha(senha: str, hash_salvo: str) -> bool:
    """Compara a senha com o hash bcrypt salvo."""
    try:
        valor = _senha_em_bytes(senha)
    except (ValueError, AttributeError):
        return False

    try:
        return bcrypt.checkpw(valor, hash_salvo.encode("ascii"))
    except (ValueError, AttributeError):
        bcrypt.checkpw(valor, HASH_FICTICIO.encode("ascii"))
        return False


def decodificar_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            validar_chave_jwt(),
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"], "enforce_minimum_key_length": True},
        )
        if type(payload["exp"]) is not int:
            return None
        return payload
    except (PyJWTError, TypeError, ValueError, OverflowError):
        return None
