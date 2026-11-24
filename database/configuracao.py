import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


PASTA_PROJETO = Path(__file__).resolve().parents[1]
load_dotenv(PASTA_PROJETO / ".env")


def carregar_url_banco():
    valor = os.getenv("DATABASE_URL")
    if not valor:
        raise RuntimeError("Configure DATABASE_URL para conectar o backend ao banco.")
    try:
        url = make_url(valor)
    except (ArgumentError, ValueError):
        raise RuntimeError("DATABASE_URL inválida. Confira a configuração do banco.") from None

    banco = url.get_backend_name()
    if banco not in ("postgresql", "sqlite"):
        raise RuntimeError("Configure DATABASE_URL para PostgreSQL ou SQLite.")
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg")
    if banco == "postgresql" and url.username is None:
        usuario = os.getenv("POSTGRES_APP_USER")
        senha = os.getenv("POSTGRES_APP_PASSWORD")
        if not usuario or not senha:
            raise RuntimeError("Configure POSTGRES_APP_USER e POSTGRES_APP_PASSWORD.")
        url = url.set(username=usuario, password=senha)
    return url


DATABASE_URL = carregar_url_banco()
