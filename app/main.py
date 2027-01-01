from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.auth_routes import auth_router
from app.cadastros_routes import cadastros_router
from app.email_cadastro import carregar_configuracao_smtp, confirmacao_email_habilitada
from app.estoque_routes import estoque_route
from app.itens_routes import itens_router
from app.observabilidade import configurar_observabilidade
from app.proxy import configurar_proxy
from app.security import validar_chave_jwt
from app.usuarios_routes import usuarios_router
from app.configuracao_portfolio import portfolio_habilitado, validar_destino_portfolio
from app.portfolio_routes import portfolio_router
from database.model import db


@asynccontextmanager
async def vida_da_aplicacao(app: FastAPI):
    validar_chave_jwt()
    if portfolio_habilitado():
        validar_destino_portfolio(db.url)
    if confirmacao_email_habilitada():
        carregar_configuracao_smtp()
    yield


app = FastAPI(title="Estoque hospitalar", debug=False, lifespan=vida_da_aplicacao)

configurar_observabilidade(app)
configurar_proxy(app)

app.include_router(auth_router)
app.include_router(estoque_route)
app.include_router(itens_router)
app.include_router(cadastros_router)
app.include_router(usuarios_router)
app.include_router(portfolio_router)
