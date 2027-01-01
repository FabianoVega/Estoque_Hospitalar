import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


logger = logging.getLogger("estoque.requisicoes")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console)


def _dados_seguros_do_erro(erro):
    dados = {"tipo_erro": type(erro).__name__}
    trecho = erro.__traceback__

    while trecho is not None and trecho.tb_next is not None:
        trecho = trecho.tb_next

    if trecho is not None:
        dados["arquivo"] = Path(trecho.tb_frame.f_code.co_filename).name
        dados["linha"] = trecho.tb_lineno

    return dados


def _resposta_falha(status, codigo, headers=None):
    return JSONResponse(
        status_code=status,
        content={
            "detail": "Não foi possível concluir a operação. Tente novamente.",
            "codigo_atendimento": codigo,
            "orientacao": (
                "Ao reenviar uma movimentação, use a mesma chave de operação."
            )
        },
        headers=headers
    )


def configurar_observabilidade(app: FastAPI):
    @app.middleware("http")
    async def acompanhar_requisicao(request: Request, call_next):
        codigo = uuid4().hex
        request.state.codigo_atendimento = codigo
        inicio = perf_counter()

        try:
            resposta = await call_next(request)

        except Exception as erro:
            request.state.erro_seguro = _dados_seguros_do_erro(erro)
            resposta = _resposta_falha(500, codigo)

        resposta.headers["X-Request-ID"] = codigo
        resposta.headers["Cache-Control"] = "no-store"

        evento = {
            "instante": datetime.now(timezone.utc).isoformat(),
            "codigo_atendimento": codigo,
            "metodo": request.method,
            "rota": getattr(
                request.scope.get("route"), "path", "nao_identificada"
            ),
            "status": resposta.status_code,
            "duracao_ms": round((perf_counter() - inicio) * 1000, 2)
        }
        evento.update(getattr(request.state, "erro_seguro", {}))
        nivel = logging.ERROR if resposta.status_code >= 500 else logging.INFO
        logger.log(nivel, json.dumps(evento))
        return resposta

    @app.exception_handler(StarletteHTTPException)
    async def tratar_erro_http(request: Request, erro: StarletteHTTPException):
        codigo = request.state.codigo_atendimento

        if erro.status_code >= 500:
            causa = erro.__context__ or erro
            request.state.erro_seguro = _dados_seguros_do_erro(causa)
            return _resposta_falha(erro.status_code, codigo, erro.headers)

        return JSONResponse(
            status_code=erro.status_code,
            content={"detail": erro.detail},
            headers=erro.headers
        )

    @app.exception_handler(RequestValidationError)
    async def tratar_validacao(request: Request, erro: RequestValidationError):
        mensagens = {
            "missing": "Campo obrigatório.",
            "extra_forbidden": "Campo não permitido.",
            "int_type": "Informe um número inteiro.",
            "int_parsing": "Informe um número inteiro.",
            "greater_than": "Valor abaixo ou igual ao mínimo permitido.",
            "greater_than_equal": "Valor abaixo do mínimo permitido.",
            "less_than_equal": "Valor acima do limite permitido.",
            "literal_error": "Opção inválida.",
            "string_too_short": "Texto abaixo do tamanho mínimo.",
            "string_too_long": "Texto acima do tamanho máximo.",
            "date_future": "Informe uma data futura."
        }
        detalhes = [
            {
                "loc": item["loc"][:-1] if item["type"] == "extra_forbidden" else item["loc"],
                "msg": mensagens.get(item["type"], "Valor inválido.")
            }
            for item in erro.errors()[:20]
        ]

        return JSONResponse(
            status_code=422,
            content={
                "detail": detalhes,
                "codigo_atendimento": request.state.codigo_atendimento
            }
        )
