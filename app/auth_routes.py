from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.configuracao_portfolio import portfolio_habilitado
from app.confirmacao_cadastro import (
    SEGUNDOS_REENVIO, VALIDADE_MINUTOS, confirmar_codigo, consumir_comprovante, solicitar_codigo,
)
from app.dependences import pegar_sessao, pegar_usuario_atual, conta_liberada
from app.email_cadastro import carregar_configuracao_smtp, confirmacao_email_habilitada, enviar_codigo_cadastro
from app.limites_auth import limitar_cadastro, limitar_confirmacao_codigo, limitar_envio_codigo, limitar_login
from app.schemas import (
    ConfirmarEmailCadastroSchema, LoginSchema, SolicitarCodigoCadastroSchema, UsuarioRespostaSchema, UsuarioSchema,
)
from app.security import HASH_FICTICIO, gerar_hash, verificar_senha, criar_token
from database.model import Usuario


auth_router = APIRouter(prefix="/auth", tags=["auth"])

def _credenciais_invalidas():
    return HTTPException(
        status_code=401,
        detail="E-mail ou senha inválidos.",
        headers={"WWW-Authenticate": "Bearer"}
    )


@auth_router.get("/")
def home():
    return {"message": "Serviço de autenticação disponível."}


@auth_router.get("/cadastro/configuracao")
def configuracao_cadastro():
    return {"confirmacao_email": confirmacao_email_habilitada()}


def exigir_confirmacao_email_habilitada():
    if not confirmacao_email_habilitada():
        raise HTTPException(status_code=404, detail="Confirmação de e-mail indisponível.")


@auth_router.post(
    "/cadastro/enviar_codigo", status_code=202,
    dependencies=[Depends(exigir_confirmacao_email_habilitada), Depends(limitar_envio_codigo)],
)
def enviar_codigo(
    dados: SolicitarCodigoCadastroSchema, tarefas: BackgroundTasks, session: Session = Depends(pegar_sessao),
):
    config = carregar_configuracao_smtp()
    email = str(dados.email).casefold()
    desafio, codigo = solicitar_codigo(session, email, dados.desafio)
    if codigo is not None:
        tarefas.add_task(enviar_codigo_cadastro, config, email, codigo, VALIDADE_MINUTOS)
    return {"desafio": desafio, "reenviar_em_segundos": SEGUNDOS_REENVIO}


@auth_router.post(
    "/cadastro/confirmar_email",
    dependencies=[Depends(exigir_confirmacao_email_habilitada), Depends(limitar_confirmacao_codigo)],
)
def confirmar_email(dados: ConfirmarEmailCadastroSchema, session: Session = Depends(pegar_sessao)):
    comprovante = confirmar_codigo(session, str(dados.email).casefold(), dados.desafio, dados.codigo)
    if comprovante is None:
        raise HTTPException(status_code=422, detail={"codigo": "CODIGO_EMAIL_INVALIDO"})
    return {"comprovante_email": comprovante}


@auth_router.post("/criar_conta", status_code=201, dependencies=[Depends(limitar_cadastro)])
def criar_conta(
    usuario: UsuarioSchema,
    session: Session = Depends(pegar_sessao)
):
    if portfolio_habilitado():
        raise HTTPException(status_code=403, detail="Use a conta de visitante para explorar a demonstração.")

    email = str(usuario.email).casefold()

    try:
        confirmado_em = None
        if confirmacao_email_habilitada():
            if usuario.comprovante_email:
                confirmado_em = consumir_comprovante(session, email, usuario.comprovante_email)
            if confirmado_em is None:
                raise HTTPException(status_code=422, detail={"codigo": "CONFIRMACAO_EMAIL_NECESSARIA"})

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
        novo_usuario.email_confirmado_em = confirmado_em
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

    return {"message": "Cadastro recebido. Aguarde a liberação de um administrador."}


@auth_router.post("/login", dependencies=[Depends(limitar_login)])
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
