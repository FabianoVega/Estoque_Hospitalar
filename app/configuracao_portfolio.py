"""Configuração explícita da demonstração; desativada nos demais ambientes."""

import os


BANCO_PORTFOLIO = "estoque_portfolio"
EMAIL_VISITANTE = "visitante@portfolio.example.com"
# Credencial pública e deliberada de uma conta exclusivamente de consulta.
SENHA_VISITANTE = "Visita-Estoque-2026!"


def portfolio_habilitado() -> bool:
    return os.getenv("ESTOQUE_PORTFOLIO") == "1"


def visitante_restrito(usuario) -> bool:
    return not (
        portfolio_habilitado()
        and usuario.email == EMAIL_VISITANTE
        and (usuario.admin is not False or usuario.funcao != "consulta")
    )


def validar_destino_portfolio(url):
    if (
        not portfolio_habilitado()
        or url.get_backend_name() != "postgresql"
        or url.database != BANCO_PORTFOLIO
    ):
        raise RuntimeError(
            "A demonstração exige ESTOQUE_PORTFOLIO=1 e o banco exclusivo estoque_portfolio."
        )
