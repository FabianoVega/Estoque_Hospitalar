"""Inicializa somente o banco dedicado do Compose de portfólio."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.configuracao_portfolio import BANCO_PORTFOLIO, validar_destino_portfolio
from app.dados_portfolio import semear_portfolio
from database.model import db


RAIZ = Path(__file__).resolve().parents[1]
PAPEL = "estoque_portfolio_app"


def preparar():
    validar_destino_portfolio(db.url)
    senha_app = os.environ.get("PORTFOLIO_SENHA_APP", "")
    senha_equipe = os.environ.get("PORTFOLIO_SENHA_EQUIPE", "")
    if not 24 <= len(senha_app) <= 128 or not 16 <= len(senha_equipe.encode("utf-8")) <= 72:
        raise RuntimeError("Gere as senhas locais com iniciar-portfolio.ps1 antes de inicializar.")
    with db.connect() as conexao:
        if conexao.scalar(text("SELECT current_database()")) != BANCO_PORTFOLIO:
            raise RuntimeError("Conexão recusada: o banco real difere do destino de portfólio.")

    command.upgrade(Config(str(RAIZ / "alembic.ini")), "head")
    with Session(db) as sessao, sessao.begin():
        criada = semear_portfolio(sessao, senha_equipe)

    # A API não recebe a senha do proprietário nem privilégios para migrar tabelas.
    with db.connect().execution_options(isolation_level="AUTOCOMMIT") as conexao:
        with conexao.connection.driver_connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (PAPEL,))
            if cursor.fetchone() is None:
                cursor.execute(sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD {}").format(
                    sql.Identifier(PAPEL), sql.Literal(senha_app),
                ))
            else:
                cursor.execute(sql.SQL("ALTER ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD {}").format(
                    sql.Identifier(PAPEL), sql.Literal(senha_app),
                ))
            cursor.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
            permissoes = (RAIZ / "database" / "permissoes_postgres.sql").read_text(encoding="utf-8")
            cursor.execute(sql.SQL(permissoes.replace(':"papel"', sql.Identifier(PAPEL).as_string(cursor))))
    print("Demonstração inicializada." if criada else "Demonstração já inicializada; registros preservados.")


if __name__ == "__main__":
    preparar()
