import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


PASTA_PROJETO = Path(__file__).resolve().parents[1]

load_dotenv(PASTA_PROJETO / ".env")

DATABASE_URL = make_url(os.environ["DATABASE_URL"])

if (
    DATABASE_URL.get_backend_name() == "postgresql"
    and DATABASE_URL.username is None
):
    DATABASE_URL = DATABASE_URL.set(
        username=os.environ["POSTGRES_APP_USER"],
        password=os.environ["POSTGRES_APP_PASSWORD"],
    )