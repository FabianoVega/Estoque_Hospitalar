from database.model import db, Usuario
from sqlalchemy.orm import sessionmaker, Session
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.security import decodificar_token
from fastapi import Depends, HTTPException

esquema_seguranca = HTTPBearer()

def validar_token(
    credenciais: HTTPAuthorizationCredentials = Depends(esquema_seguranca)
):
    token = credenciais.credentials
    payload = decodificar_token(token)

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Token inválido ou expirado"
        )

    return payload

def pegar_sessao():
    try:
        Session = sessionmaker(bind=db)
        session = Session()
        yield session
    finally:
        session.close()

def conta_liberada(usuario: Usuario) -> bool:
    return usuario.ativo is True and (
        usuario.admin is True
        or usuario.funcao in (
            "farmaceutico",
            "enfermagem",
            "consulta"
        )
    )

def pegar_usuario_atual(##aqui vemos se o usuario possui permissao e um token valido para acessar e também se esta ativo
    payload: dict = Depends(validar_token),
    session: Session = Depends(pegar_sessao)
):
    usuario_id = payload.get("sub")

    if usuario_id is None:
        raise HTTPException(
            status_code=401,
            detail="Token sem identificação de usuário"
        )
    try:
        usuario_id = int(usuario_id)
    except (ValueError, TypeError):
        raise HTTPException(
        status_code=401,
        detail="Identificação inválida no token"
    )
    usuario = session.query(Usuario).filter(
        Usuario.id == usuario_id
    ).first()

    if usuario is None:
        raise HTTPException(
            status_code=401,
            detail="Usuário do token não encontrado"
        )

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
            detail="Apenas farmacêuticos podem gerenciar medicamentos"
        )

    return usuario

def exigir_administrador(
    usuario: Usuario = Depends(pegar_usuario_atual)
):
    if not usuario.admin:
        raise HTTPException(
            status_code=403,
            detail="Apenas administradores podem gerenciar usuários."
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

