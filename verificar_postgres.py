import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text


arquivo_env = Path(__file__).resolve().parent / ".env"
load_dotenv(arquivo_env)

endereco = URL.create(
    drivername="postgresql+psycopg",
    username="postgres",
    password=os.environ["POSTGRES_PASSWORD"],
    host="127.0.0.1",
    port=5433,
    database=os.environ["POSTGRES_DB"],
)

motor = create_engine(
    endereco,
    connect_args={"connect_timeout": 5},
)

with motor.connect() as conexao:
    resultado = conexao.execute(
        text("SELECT current_database(), current_user;")
    ).one()

    print("Banco:", resultado[0])
    print("Usuário:", resultado[1])

motor.dispose()