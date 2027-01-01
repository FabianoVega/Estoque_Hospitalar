"""Serve o build do React e a API pelo mesmo endereço."""

from contextlib import asynccontextmanager
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Receive, Scope, Send

from app.main import app as api
from database.model import Usuario, db


DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
LIMITE_CORPO = 64 * 1024


class ArquivosFrontend(StaticFiles):
    async def get_response(self, path: str, scope: Scope):
        caminho = Path(path)
        if any(parte.startswith(".") for parte in caminho.parts):
            raise HTTPException(status_code=404)
        try:
            return await super().get_response(path, scope)
        except HTTPException as erro:
            if (
                erro.status_code != 404
                or caminho.suffix
                or caminho.parts[:1] in (("assets",), ("api",))
            ):
                raise
        return await super().get_response("index.html", scope)


class LimitarCorpoApi:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            await self.app(scope, receive, send)
            return

        corpo: bytearray | None = bytearray()
        while True:
            mensagem = await receive()
            if mensagem["type"] == "http.disconnect":
                return
            trecho = mensagem.get("body", b"")
            if len(corpo) + len(trecho) > LIMITE_CORPO:
                resposta = JSONResponse(
                    {"detail": "A requisição excede 64 KiB."},
                    status_code=413,
                    headers={"Cache-Control": "no-store"},
                )
                await resposta(scope, receive, send)
                return
            corpo.extend(trecho)
            if not mensagem.get("more_body", False):
                break

        async def receber():
            nonlocal corpo
            if corpo is None:
                return await receive()
            mensagem = {"type": "http.request", "body": bytes(corpo)}
            corpo = None
            return mensagem

        await self.app(scope, receber, send)


@asynccontextmanager
async def vida_da_publicacao(_app: Starlette):
    if not (DIST / "index.html").is_file():
        raise RuntimeError("Gere o build do frontend antes de iniciar a publicação.")
    if db.dialect.name != "postgresql":
        raise RuntimeError("Configure o PostgreSQL da demonstração em DATABASE_URL.")
    async with api.router.lifespan_context(api):
        try:
            with db.connect() as conexao:
                conexao.execute(select(Usuario.id).limit(1))
        except SQLAlchemyError:
            raise RuntimeError(
                "Confira se o PostgreSQL foi migrado e se a aplicação tem acesso."
            ) from None
        yield


async def saude(_request):
    return JSONResponse({"status": "ok"})


app = Starlette(
    lifespan=vida_da_publicacao,
    routes=[
        Route("/healthz", saude),
        Mount("/api", app=LimitarCorpoApi(api)),
        Mount("/", app=ArquivosFrontend(directory=DIST, check_dir=False, html=True)),
    ],
)
