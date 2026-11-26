import secrets
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.main import app
from app import security
from app.dependences import pegar_sessao
from database.model import (
    Base,
    Usuario,
    ativar_chaves_estrangeiras
)


class TestPerfilHTTP(unittest.TestCase):
    def setUp(self):
        self.motor = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        self.addCleanup(self.motor.dispose)

        self.assertEqual(self.motor.dialect.name, "sqlite")
        self.assertIn(
            self.motor.url.database,
            (None, "", ":memory:")
        )

        event.listen(
            self.motor, "connect", ativar_chaves_estrangeiras
        )
        Base.metadata.create_all(self.motor)

        with Session(self.motor) as sessao:
            usuario = Usuario(
                nome="Farmacêutico fictício",
                email="teste@example.com",
                senha="hash-ficticio-nao-usado-no-login",
                funcao="farmaceutico"
            )
            sessao.add(usuario)
            sessao.commit()
            self.usuario_id = usuario.id

        chave = patch.object(
            security, "SECRET_KEY", secrets.token_urlsafe(48)
        )
        chave.start()
        self.addCleanup(chave.stop)

        def sessao_de_teste():
            with Session(self.motor) as sessao:
                yield sessao

        anteriores = app.dependency_overrides.copy()

        def restaurar_dependencias():
            app.dependency_overrides.clear()
            app.dependency_overrides.update(anteriores)

        self.addCleanup(restaurar_dependencias)
        app.dependency_overrides[pegar_sessao] = sessao_de_teste

        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def _autorizacao(self):
        token = security.criar_token(self.usuario_id)
        return {"Authorization": f"Bearer {token}"}

    def test_sem_token_bloqueia_perfil(self):
        resposta = self.client.get("/auth/me")

        self.assertEqual(resposta.status_code, 401)
        self.assertNotIn("nome", resposta.json())

    def test_token_invalido_bloqueia_perfil(self):
        resposta = self.client.get(
            "/auth/me",
            headers={"Authorization": "Bearer token-invalido"}
        )

        self.assertEqual(resposta.status_code, 401)
        self.assertNotIn("nome", resposta.json())

    def test_token_valido_retorna_somente_perfil(self):
        resposta = self.client.get(
            "/auth/me",
            headers=self._autorizacao()
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {
            "id": self.usuario_id,
            "nome": "Farmacêutico fictício",
            "funcao": "farmaceutico",
            "admin": False,
        })

    def test_usuario_inativado_bloqueia_token_ja_emitido(self):
        autorizacao = self._autorizacao()

        with Session(self.motor) as sessao:
            usuario = sessao.get(Usuario, self.usuario_id)
            usuario.ativo = False
            sessao.commit()

        resposta = self.client.get(
            "/auth/me",
            headers=autorizacao
        )

        self.assertEqual(resposta.status_code, 403)
        self.assertNotIn("nome", resposta.json())

    def test_perfil_informa_administrador_sem_expor_credenciais(self):
        with Session(self.motor) as sessao:
            usuario = sessao.get(Usuario, self.usuario_id)
            usuario.admin = True
            sessao.commit()
        resposta = self.client.get("/auth/me", headers=self._autorizacao())
        self.assertEqual(resposta.status_code, 200)
        self.assertIs(resposta.json()["admin"], True)
        self.assertEqual(set(resposta.json()), {"id", "nome", "funcao", "admin"})


if __name__ == "__main__":
    unittest.main()
