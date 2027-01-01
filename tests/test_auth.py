import secrets
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import auth_routes as auth
from app import security
from app.dependences import pegar_usuario_atual
from app.schemas import UsuarioSchema, LoginSchema
from database.model import Base, Usuario, ativar_chaves_estrangeiras


class TestAutenticacao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.senha = "Uma frase longa para teste1!"
        cls.hash_teste = security.gerar_hash(cls.senha)

    def setUp(self):
        self.motor = create_engine("sqlite://", poolclass=StaticPool)
        self.addCleanup(self.motor.dispose)
        self.assertEqual(self.motor.dialect.name, "sqlite")
        self.assertIn(self.motor.url.database, (None, "", ":memory:"))
        event.listen(self.motor, "connect", ativar_chaves_estrangeiras)
        Base.metadata.create_all(self.motor)

        self.sessao = Session(self.motor)
        self.addCleanup(self.sessao.close)

        chave = patch.object(
            security, "SECRET_KEY", secrets.token_urlsafe(48)
        )
        chave.start()
        self.addCleanup(chave.stop)

        self.email = "farmaceutico@example.com"
        usuario = Usuario(
            nome="Usuário fictício",
            email=self.email,
            senha=self.hash_teste,
            funcao="farmaceutico"
        )
        self.sessao.add(usuario)
        self.sessao.commit()
        self.usuario_id = usuario.id

    def _cadastro(self, **alteracoes):
        dados = {
            "nome": "  Novo usuário  ",
            "email": "  NOVO@Example.COM  ",
            "senha": self.senha
        }
        dados.update(alteracoes)
        return UsuarioSchema(**dados)

    def _login(self, email=None, senha=None):
        return auth.login(
            login_schema=LoginSchema(
                email=self.email if email is None else email,
                senha=self.senha if senha is None else senha
            ),
            session=self.sessao
        )
    def test_perfil_retorna_somente_campos_permitidos(self):
        token = security.criar_token(self.usuario_id)
        payload = security.decodificar_token(token)

        usuario = pegar_usuario_atual(
            payload=payload, session=self.sessao
        )

        resposta = auth.consultar_meu_perfil(
            usuario_atual=usuario
        ).model_dump()

        self.assertEqual(resposta, {
            "id": self.usuario_id,
            "nome": "Usuário fictício",
            "funcao": "farmaceutico",
            "admin": False,
        })    
    def test_cadastro_rejeita_dados_invalidos(self):
        casos = [
            {"email": "sem-formato"},
            {"nome": " "},
            {"senha": "123"},
            {"senha": "á" * 37},
            {"admin": True},
            {"funcao": "farmaceutico"}
        ]
        for alteracao in casos:
            with self.subTest(campo=next(iter(alteracao))):
                with self.assertRaises(ValidationError):
                    self._cadastro(**alteracao)

    def test_cadastro_salva_hash_sem_privilegios(self):
        auth.criar_conta(
            usuario=self._cadastro(), session=self.sessao
        )
        usuario = self.sessao.query(Usuario).filter(
            Usuario.email == "novo@example.com"
        ).one()

        self.assertEqual(usuario.nome, "Novo usuário")
        self.assertNotEqual(usuario.senha, self.senha)
        self.assertTrue(
            security.verificar_senha(self.senha, usuario.senha)
        )
        self.assertFalse(usuario.admin)
        self.assertEqual(usuario.funcao, "")
        self.assertFalse(usuario.ativo)

    def test_cadastro_duplicado_nao_cria_outra_conta(self):
        with self.assertRaises(HTTPException) as erro:
            auth.criar_conta(
                usuario=self._cadastro(email=self.email.upper()),
                session=self.sessao
            )
        self.assertEqual(erro.exception.status_code, 409)
        self.assertEqual(self.sessao.query(Usuario).count(), 1)
    def test_cadastro_so_acessa_apos_liberacao(self):
        from app.usuarios_routes import atualizar_acesso
        from app.schemas import UsuarioAcessoSchema

        auth.criar_conta(
            usuario=self._cadastro(), session=self.sessao
        )

        novo = self.sessao.query(Usuario).filter(
            Usuario.email == "novo@example.com"
        ).one()
        novo_id = novo.id

        credenciais = LoginSchema(
            email=novo.email,
            senha=self.senha
        )

        with patch.object(auth, "criar_token") as emitir:
            with self.assertRaises(HTTPException) as erro:
                auth.login(
                    login_schema=credenciais,
                    session=self.sessao
                )

            self.assertEqual(erro.exception.status_code, 403)
            self.assertEqual(
                erro.exception.detail,
                {"codigo": "ACESSO_NAO_LIBERADO"},
            )
            emitir.assert_not_called()
        with self.assertRaises(HTTPException) as erro:
            pegar_usuario_atual(
                payload={"sub": str(novo_id)},
                session=self.sessao
            )

        self.assertEqual(erro.exception.status_code, 403)

        administrador = Usuario(
            nome="Administrador fictício",
            email="admin@example.com",
            senha=self.hash_teste,
            admin=True,
            ativo=True
        )
        self.sessao.add(administrador)
        self.sessao.commit()

        atualizar_acesso(
            dados=UsuarioAcessoSchema(
                funcao="farmaceutico",
                ativo=True
            ),
            usuario_id=novo_id,
            administrador=administrador,
            session=self.sessao
        )

        resposta = auth.login(
            login_schema=credenciais,
            session=self.sessao
        )
        payload = security.decodificar_token(
            resposta["access_token"]
        )
        usuario = pegar_usuario_atual(
            payload=payload,
            session=self.sessao
        )

        self.assertEqual(usuario.id, novo_id)    
    def test_login_valido_emite_token_do_usuario(self):
        resposta = self._login(email="  " + self.email.upper() + "  ")
        payload = security.decodificar_token(resposta["access_token"])

        self.assertEqual(resposta["token_type"], "bearer")
        self.assertIsNotNone(payload)
        self.assertEqual(payload["sub"], str(self.usuario_id))
        self.assertIn("exp", payload)

    def test_login_preserva_senha_curta_legada(self):
        usuario = self.sessao.get(Usuario, self.usuario_id)
        # Fixture criada pelo Passlib 1.7.4, usado antes desta versão.
        usuario.senha = "$2b$12$qw5yDhlpF8OtGmeTXC0JuOVShr5ImSOjjpRtBuUNjLsPzBk0vZl/e"
        self.sessao.commit()

        resposta = self._login(senha="123")
        payload = security.decodificar_token(resposta["access_token"])
        self.assertIsNotNone(payload)
        self.assertEqual(payload["sub"], str(self.usuario_id))

    def test_login_invalido_nao_revela_motivo_nem_emite_token(self):
        casos = [
            (self.email, "senha incorreta", True),
            ("ausente@example.com", self.senha, True),
            (self.email, "senha incorreta", False)
        ]
        for email, senha, ativo in casos:
            with self.subTest(email_ausente=email != self.email, ativo=ativo):
                usuario = self.sessao.get(Usuario, self.usuario_id)
                usuario.ativo = ativo
                self.sessao.commit()

                with patch.object(auth, "criar_token") as emitir:
                    with self.assertRaises(HTTPException) as erro:
                        self._login(email=email, senha=senha)

                    emitir.assert_not_called()
                    self.assertEqual(erro.exception.status_code, 401)
                    self.assertEqual(
                        erro.exception.detail, "E-mail ou senha inválidos."
                    )

    def test_falha_no_commit_reverte_cadastro(self):
        with patch.object(
            self.sessao, "commit",
            side_effect=SQLAlchemyError("Falha simulada")
        ):
            with self.assertRaises(HTTPException) as erro:
                auth.criar_conta(
                    usuario=self._cadastro(), session=self.sessao
                )
        self.assertEqual(erro.exception.status_code, 503)
        self.assertEqual(self.sessao.query(Usuario).count(), 1)

    def test_token_legado_hs256_permanece_valido(self):
        token = (
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
            "eyJzdWIiOiIxMCIsImV4cCI6MTkwNzc2NjAwMH0."
            "FOBzEqEZRhydBheo2Na9G8VDNahXalJb4Ro-YEqc0-U"
        )
        chave = "uma-chave-ficticia-com-mais-de-32-bytes-para-testes"
        # Token gerado pelo python-jose, com relógio fixado antes da expiração da fixture.
        with patch.object(security, "SECRET_KEY", chave), patch("jwt.api_jwt.datetime") as relogio:
            relogio.now.return_value = datetime(2030, 6, 15, 14, tzinfo=timezone.utc)
            self.assertEqual(security.decodificar_token(token), {"sub": "10", "exp": 1907766000})

    def test_token_com_outra_assinatura_e_rejeitado(self):
        token = jwt.encode(
            {
                "sub": str(self.usuario_id),
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5)
            },
            secrets.token_urlsafe(48),
            algorithm=security.ALGORITHM
        )
        self.assertIsNone(security.decodificar_token(token))

    def test_token_expirado_e_rejeitado(self):
        with patch.object(security, "TEMPO_EXPIRACAO_TOKEN", -1):
            token = security.criar_token(self.usuario_id)
        self.assertIsNone(security.decodificar_token(token))

    def test_token_sem_campos_obrigatorios_e_rejeitado(self):
        casos = [
            {"sub": str(self.usuario_id)},
            {"exp": datetime.now(timezone.utc) + timedelta(minutes=5)}
        ]
        for payload in casos:
            with self.subTest(campos=list(payload)):
                token = jwt.encode(
                    payload, security.SECRET_KEY,
                    algorithm=security.ALGORITHM
                )
                self.assertIsNone(security.decodificar_token(token))

    def test_token_com_expiracao_malformada_e_rejeitado(self):
        for expiracao in (None, "invalida", float("inf")):
            with self.subTest(expiracao=expiracao):
                token = jwt.encode(
                    {"sub": str(self.usuario_id), "exp": expiracao},
                    security.SECRET_KEY,
                    algorithm=security.ALGORITHM
                )
                self.assertIsNone(security.decodificar_token(token))

    def test_token_valido_nao_substitui_consulta_do_usuario(self):
        token = security.criar_token(999999)
        payload = security.decodificar_token(token)

        self.assertIsNotNone(payload)
        with self.assertRaises(HTTPException) as erro:
            pegar_usuario_atual(
                payload=payload, session=self.sessao
            )
        self.assertEqual(erro.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
