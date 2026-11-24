from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.auth_routes import auth_router
from app.cadastros_routes import cadastros_router
from app.estoque_routes import estoque_route
from app.itens_routes import itens_router
from app.observabilidade import configurar_observabilidade
from app.security import validar_chave_jwt
from app.usuarios_routes import usuarios_router


@asynccontextmanager
async def vida_da_aplicacao(app: FastAPI):
    validar_chave_jwt()
    yield


app = FastAPI(title="Estoque hospitalar", debug=False, lifespan=vida_da_aplicacao)

configurar_observabilidade(app)

app.include_router(auth_router)
app.include_router(estoque_route)
app.include_router(itens_router)
app.include_router(cadastros_router)
app.include_router(usuarios_router)
