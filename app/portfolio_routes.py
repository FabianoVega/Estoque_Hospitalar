"""Apresentação pública da demonstração, sem contornar o login normal."""

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.configuracao_portfolio import (
    EMAIL_VISITANTE, SENHA_VISITANTE, portfolio_habilitado, visitante_restrito,
)
from app.dependences import pegar_sessao
from database.model import Usuario


portfolio_router = APIRouter(tags=["apresentação"])


@portfolio_router.get("/apresentacao")
def apresentacao(response: Response, session: Session = Depends(pegar_sessao)):
    response.headers["Cache-Control"] = "no-store"
    if not portfolio_habilitado():
        return {"demonstracao": False}
    try:
        usuario = session.scalar(select(Usuario).where(Usuario.email == EMAIL_VISITANTE))
        disponivel = usuario is not None and usuario.ativo is True and visitante_restrito(usuario)
    except SQLAlchemyError:
        disponivel = False
    if not disponivel:
        raise HTTPException(status_code=503, detail="A demonstração está indisponível.")
    return {
        "demonstracao": True,
        "email": EMAIL_VISITANTE,
        "senha": SENHA_VISITANTE,
    }
