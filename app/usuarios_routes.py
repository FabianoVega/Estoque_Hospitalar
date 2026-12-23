from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.dependences import pegar_sessao, exigir_administrador
from app.schemas import UsuarioAdministracaoSchema, UsuarioAcessoSchema
from database.model import AuditoriaAcesso, Usuario


usuarios_router = APIRouter(
    prefix="/usuarios",
    tags=["usuarios"]
)


@usuarios_router.get(
    "/",
    response_model=list[UsuarioAdministracaoSchema]
)
def listar_usuarios(
    limite: int = Query(default=20, ge=1, le=100),
    inicio: int = Query(default=0, ge=0),
    administrador: Usuario = Depends(exigir_administrador),
    session: Session = Depends(pegar_sessao)
):
    try:
        usuarios = (
            session.query(
                Usuario.id,
                Usuario.nome,
                Usuario.email,
                Usuario.funcao,
                Usuario.ativo,
                Usuario.admin,
                Usuario.email_confirmado_em,
            )
            .order_by(Usuario.id)
            .offset(inicio)
            .limit(limite)
            .all()
        )

        return [
            UsuarioAdministracaoSchema.model_validate(usuario)
            for usuario in usuarios
        ]

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar os usuários."
        )


@usuarios_router.put(
    "/{usuario_id}/acesso",
    response_model=UsuarioAdministracaoSchema
)
def atualizar_acesso(
    dados: UsuarioAcessoSchema,
    usuario_id: int = Path(ge=1),
    administrador: Usuario = Depends(exigir_administrador),
    session: Session = Depends(pegar_sessao)
):
    try:
        usuario = session.get(Usuario, usuario_id)

        if usuario is None:
            raise HTTPException(
                status_code=404,
                detail="Usuário não encontrado."
            )

        if usuario.admin is not False or usuario.id == administrador.id:
            raise HTTPException(
                status_code=409,
                detail="Esta rota não altera contas administrativas."
            )
        if dados.ativo and not dados.funcao:
            raise HTTPException(
                status_code=422,
                detail="Escolha um perfil para liberar o acesso."
            )
        resposta = UsuarioAdministracaoSchema.model_validate(usuario)

        if usuario.funcao == dados.funcao and usuario.ativo == dados.ativo:
            return resposta

        alterados = (
            session.query(Usuario)
            .filter(
                Usuario.id == usuario_id,
                Usuario.admin.is_(False),
                Usuario.funcao == usuario.funcao,
                Usuario.ativo == usuario.ativo
            )
            .update(
                {
                    Usuario.funcao: dados.funcao,
                    Usuario.ativo: dados.ativo
                },
                synchronize_session=False
            )
        )

        if alterados != 1:
            raise HTTPException(
                status_code=409,
                detail="A conta mudou durante a operação. Consulte novamente."
            )

        session.add(AuditoriaAcesso(
            administrador_id=administrador.id,
            usuario_id=usuario_id,
            funcao_anterior=usuario.funcao,
            ativo_anterior=usuario.ativo,
            funcao_nova=dados.funcao,
            ativo_novo=dados.ativo,
            data_alteracao=datetime.now(timezone.utc),
        ))
        session.commit()

        return resposta.model_copy(update=dados.model_dump())

    except HTTPException:
        session.rollback()
        raise

    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            status_code=503,
            detail="Não foi possível atualizar o acesso."
        )
