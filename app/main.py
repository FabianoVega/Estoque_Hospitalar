from fastapi import FastAPI

from app.auth_routes import auth_router
from app.estoque_routes import estoque_route
from app.observabilidade import configurar_observabilidade
from app.usuarios_routes import usuarios_router

app = FastAPI(debug=False)

configurar_observabilidade(app)

app.include_router(auth_router)
app.include_router(estoque_route)
app.include_router(usuarios_router)