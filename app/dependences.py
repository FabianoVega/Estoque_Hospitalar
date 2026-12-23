from database.model import db, Usuario
from sqlalchemy.orm import sessionmaker, Session
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.security import decodificar_token
from fastapi import Depends, HTTPException
from app.configuracao_portfolio import visitante_restrito

esquema_seguranca = HTTPBearer()
FabricaSessao = sessionmaker(bind=db)


def _token_invalido():
    return HTTPException(
        status_code=401,
        detail="Token inválido ou expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )


def validar_token(
    credenciais: HTTPAuthorizationCredentials = Depends(esquema_seguranca)
):
    payload = decodificar_token(credenciais.credentials)
    if payload is None:
        raise _token_invalido()
    return payload


def pegar_sessao():
    with FabricaSessao() as session:
        yield session

def conta_liberada(usuario: Usuario) -> bool:
    return visitante_restrito(usuario) and usuario.ativo is True and (
        usuario.admin is True
        or usuario.funcao in (
            "farmaceutico",
            "enfermagem",
            "consulta"
        )
    )

def pegar_usuario_atual(
    payload: dict = Depends(validar_token),
    session: Session = Depends(pegar_sessao)
):
    identificacao = payload.get("sub")
    if (
        not isinstance(identificacao, str)
        or not (1 <= len(identificacao) <= 10)
        or not identificacao.isascii()
        or not identificacao.isdecimal()
    ):
        raise _token_invalido()
    usuario_id = int(identificacao)
    if not 1 <= usuario_id <= 2_147_483_647:
        raise _token_invalido()
    usuario = session.get(Usuario, usuario_id)

    if usuario is None:
        raise _token_invalido()

    if not conta_liberada(usuario):
        raise HTTPException(
            status_code=403,
            detail="Acesso não liberado para esta conta."
        )

    return usuario

def exigir_farmaceutico(
    usuario: Usuario = Depends(pegar_usuario_atual)):
    if usuario.funcao != "farmaceutico":
        raise HTTPException(
            status_code=403,
            detail="Apenas farmacêuticos podem gerenciar itens do estoque."
        )

    return usuario

def exigir_administrador(
    usuario: Usuario = Depends(pegar_usuario_atual)
):
    if not usuario.admin:
        raise HTTPException(
            status_code=403,
            detail="Esta operação exige acesso de administrador."
        )

    return usuario


def exigir_gestao_cadastros(
    usuario: Usuario = Depends(pegar_usuario_atual)
):
    if usuario.admin is not True and usuario.funcao != "farmaceutico":
        raise HTTPException(
            status_code=403,
            detail="A gestão de categorias e locais de destino é restrita a farmacêuticos e administradores."
        )

    return usuario


def exigir_registro_saida(
    usuario: Usuario = Depends(pegar_usuario_atual)
):
    if usuario.funcao not in ("farmaceutico", "enfermagem"):
        raise HTTPException(
            status_code=403,
            detail="Apenas farmacêuticos e enfermagem podem registrar saídas."
        )

    return usuario

