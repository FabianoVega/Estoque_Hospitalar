from passlib.context import CryptContext
from dotenv import load_dotenv
import os
from jose import jwt,JWTError
from datetime import datetime, timedelta,timezone

load_dotenv()  # Carrega as variáveis de ambiente do arquivo .env

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM ="HS256"
TEMPO_EXPIRACAO_TOKEN = 30

def criar_token(usuario_id: int)->str:
    expiracao = datetime.now(timezone.utc) + timedelta (minutes = TEMPO_EXPIRACAO_TOKEN
    )
    payload = {
        "sub": str(usuario_id),
        "exp": expiracao
    }
    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm= ALGORITHM
    )
    return token


bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def gerar_hash(senha: str) -> str:
    """Gera um hash seguro para a senha fornecida."""
    return bcrypt_context.hash(senha)

def verificar_senha(senha: str, hash: str) -> bool:
    """Verifica se a senha fornecida corresponde ao hash."""
    return bcrypt_context.verify(senha, hash)

def decodificar_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require_exp": True,
                "require_sub": True
            }
        )
    except (JWTError, TypeError, ValueError, OverflowError):
        return None



