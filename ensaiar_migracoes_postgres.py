import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, inspect, text


pasta_projeto = Path(__file__).resolve().parent
load_dotenv(pasta_projeto / ".env")

endereco = URL.create(
    drivername="postgresql+psycopg",
    username="postgres",
    password=os.environ["POSTGRES_PASSWORD"],
    host="127.0.0.1",
    port=5433,
    database="estoque_ensaio",
)

motor = create_engine(
    endereco,
    connect_args={"connect_timeout": 5},
)

try:
    with motor.connect() as conexao:
        banco_atual = conexao.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if banco_atual != "estoque_ensaio":
            raise RuntimeError("O banco conectado não é o de ensaio.")

        tabelas = inspect(conexao).get_table_names(schema="public")

        if tabelas:
            raise RuntimeError(
                "O banco de ensaio já contém tabelas. "
                "Interrompido para revisão."
            )
finally:
    motor.dispose()

os.environ["DATABASE_URL"] = endereco.render_as_string(
    hide_password=False
)

configuracao = Config(str(pasta_projeto / "alembic.ini"))

print("1. Aplicando todas as migrações...")
command.upgrade(configuracao, "head")

print("2. Desfazendo as migrações no banco de ensaio...")
command.downgrade(configuracao, "base")

print("3. Aplicando novamente...")
command.upgrade(configuracao, "head")

print("4. Comparando o banco com os modelos...")
command.check(configuracao)

print("5. Conferindo a revisão final...")
command.current(configuracao, check_heads=True)

print("Ensaio de migrações concluído.")