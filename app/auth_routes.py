from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.dependences import pegar_sessao, pegar_usuario_atual, conta_liberada
from app.schemas import UsuarioSchema, LoginSchema, UsuarioRespostaSchema
from app.security import gerar_hash, verificar_senha, criar_token
from database.model import Usuario


auth_router = APIRouter(prefix="/auth", tags=["auth"])

# Não pertence a uma conta: serve apenas para a comparação de senha.
HASH_FICTICIO = gerar_hash("Apenas-Comparacao-Ficticia-123")


def _credenciais_invalidas():
    return HTTPException(
        status_code=401,
        detail="E-mail ou senha inválidos.",
        headers={"WWW-Authenticate": "Bearer"}
    )


@auth_router.get("/")
def home():
    return {"message": "Serviço de autenticação disponível."}


@auth_router.post("/criar_conta", status_code=201)
def criar_conta(
    usuario: UsuarioSchema,
    session: Session = Depends(pegar_sessao)
):
    email = str(usuario.email).casefold()

    try:
        existente = session.query(Usuario).filter(
            func.lower(Usuario.email) == email
        ).first()

        if existente is not None:
            raise HTTPException(
                status_code=409,
                detail="E-mail já cadastrado."
            )

        novo_usuario = Usuario(
            nome=usuario.nome,
            email=email,
            senha=gerar_hash(usuario.senha),
            admin=False,
            funcao="",
            ativo=False
        )
        session.add(novo_usuario)
        session.commit()

    except HTTPException:
        session.rollback()
        raise

    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Conflito no cadastro. Confira o e-mail informado."
        )

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Não foi possível concluir o cadastro."
        )

    return {
    "message": (
        "Cadastro recebido. Aguarde a liberação de um administrador."
    )
}


@auth_router.post("/login")
def login(
    login_schema: LoginSchema,
    session: Session = Depends(pegar_sessao)
):
    email = str(login_schema.email).casefold()

    try:
        usuario = session.query(Usuario).filter(
            func.lower(Usuario.email) == email
        ).first()

        hash_comparacao = (
            usuario.senha if usuario is not None else HASH_FICTICIO
        )
        senha_valida = verificar_senha(
            login_schema.senha, hash_comparacao
        )

        if usuario is None or not senha_valida:
            raise _credenciais_invalidas()

        if not conta_liberada(usuario):
            raise HTTPException(
                status_code=403,
                detail={"codigo": "ACESSO_NAO_LIBERADO"},
            )
        token = criar_token(usuario.id)

    except HTTPException:
        session.rollback()
        raise

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Não foi possível concluir o login."
        )

    return {
        "access_token": token,
        "token_type": "bearer",
        "message": "Login realizado com sucesso."
    }
@auth_router.get("/me", response_model=UsuarioRespostaSchema)
def consultar_meu_perfil(
    usuario_atual: Usuario = Depends(pegar_usuario_atual)
):
    return UsuarioRespostaSchema.model_validate(usuario_atual)

# @auth_router.post("/criar_conta")
# async def criar_conta(email: str, senha: str):
#     """Rota para criar uma nova conta de usuário"""
#     Session = sessionmaker(bind=db)
#     session = Session()
#     usuario = session.query(Usuario).filter(Usuario.email == email).first()
#     if usuario: #quer dizer que o email já existe
#         return {"message": "Email já cadastrado"}
#     else:
#         novo_usuario = Usuario(email=email, senha=senha)
#         session.add(novo_usuario)
#         session.commit()
#         session.refresh(novo_usuario)
#     return {"message": f"Conta criada com sucesso para o email: {email}"}

