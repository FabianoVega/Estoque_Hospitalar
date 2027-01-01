import os
import secrets
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import security
from app.dependences import pegar_sessao
from app.limites_auth import LimiteRequisicoes, limitar_cadastro, limitar_confirmacao_codigo, limitar_envio_codigo
from app.main import app
from database.model import Base, ConfirmacaoCadastro, Usuario


ENV_EMAIL_TESTE = {
    "CADASTRO_CONFIRMAR_EMAIL": "1",
    "SMTP_HOST": "127.0.0.1",
    "SMTP_PORT": "1026",
    "SMTP_REMETENTE": "estoque@example.com",
    "SMTP_TLS": "0",
    "SMTP_USUARIO": "",
    "SMTP_SENHA": "",
}


class TestConfirmacaoCadastroHTTP(unittest.TestCase):
    def setUp(self):
        self.motor = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False},
        )
        self.addCleanup(self.motor.dispose)
        Base.metadata.create_all(self.motor)
        self.enterContext(patch.dict(os.environ, ENV_EMAIL_TESTE))
        self.enterContext(patch.object(security, "SECRET_KEY", secrets.token_urlsafe(48)))
        self.relogio = self.enterContext(
            patch("app.confirmacao_cadastro.agora_utc", return_value=datetime(2032, 1, 2, 9, 0))
        )
        self.enviar_email = self.enterContext(patch("app.auth_routes.enviar_codigo_cadastro"))
        self.enterContext(
            patch("app.confirmacao_cadastro.secrets.randbelow", side_effect=[12_345, 23_456, 34_567, 45_678, 56_789, 67_890])
        )

        def sessao_teste():
            with Session(self.motor) as sessao:
                yield sessao

        self.enterContext(patch.dict(app.dependency_overrides, {
            pegar_sessao: sessao_teste,
            limitar_cadastro: LimiteRequisicoes(60, 30, 30),
            limitar_confirmacao_codigo: LimiteRequisicoes(60, 30, 30),
            limitar_envio_codigo: LimiteRequisicoes(60, 30, 30),
        }))
        self.cliente = self.enterContext(TestClient(app))
        self.email = "novaconta@example.com"
        self.cadastro = {"nome": "Conta de homologação", "email": self.email, "senha": "UmaSenha!123"}

    def _solicitar(self, desafio=None, email=None):
        resposta = self.cliente.post("/auth/cadastro/enviar_codigo", json={
            "email": email or self.email, "desafio": desafio,
        })
        self.assertEqual(resposta.status_code, 202)
        self.assertEqual(resposta.headers["Cache-Control"], "no-store")
        self.assertEqual(len(resposta.json()["desafio"]), 32)
        return resposta.json()["desafio"]

    def _confirmar(self, desafio, codigo=None, email=None):
        if codigo is None:
            codigo = self.enviar_email.call_args.args[2]
        return self.cliente.post("/auth/cadastro/confirmar_email", json={
            "email": email or self.email, "desafio": desafio, "codigo": codigo,
        })

    def test_codigo_so_permite_cadastro_pendente_ate_aprovacao(self):
        self.assertEqual(self.cliente.get("/auth/cadastro/configuracao").json(), {"confirmacao_email": True})
        rota = "/auth/criar_conta"
        self.assertEqual(self.cliente.post(rota, json=self.cadastro).status_code, 422)
        desafio = self._solicitar(email=self.email.upper())
        self.assertEqual(self.enviar_email.call_args.args[1], self.email)
        codigo = self.enviar_email.call_args.args[2]
        self.assertEqual(codigo, "012345")
        with Session(self.motor) as sessao:
            self.assertIsNone(sessao.scalar(select(Usuario.id)))
            self.assertNotEqual(sessao.get(ConfirmacaoCadastro, self.email).codigo_mac, codigo)

        confirmacao = self._confirmar(desafio)
        self.assertEqual(confirmacao.status_code, 200)
        self.assertEqual(self._confirmar(desafio).status_code, 422)
        comprovante = confirmacao.json()["comprovante_email"]
        registro = {**self.cadastro, "comprovante_email": comprovante}
        self.assertEqual(self.cliente.post(rota, json={**registro, "admin": True}).status_code, 422)
        self.assertEqual(self.cliente.post(rota, json={**registro, "email": "outra@example.com"}).status_code, 422)
        criada = self.cliente.post(rota, json=registro)
        self.assertEqual(criada.status_code, 201)
        self.assertNotIn("access_token", criada.json())
        self.assertEqual(self.cliente.post(rota, json=registro).status_code, 422)

        with Session(self.motor) as sessao:
            self.assertIsNone(sessao.get(ConfirmacaoCadastro, self.email))
            conta = sessao.scalar(select(Usuario).where(Usuario.email == self.email))
            self.assertEqual((conta.ativo, conta.admin, conta.funcao), (False, False, ""))
            self.assertIsNotNone(conta.email_confirmado_em)
            conta_id = conta.id
            admin = Usuario("Admin de teste", "admin@example.com", "hash-ficticio", admin=True)
            sessao.add(admin)
            sessao.commit()
            token_admin = security.criar_token(admin.id)

        login = {"email": self.email, "senha": self.cadastro["senha"]}
        self.assertEqual(
            self.cliente.post("/auth/login", json=login).json(),
            {"detail": {"codigo": "ACESSO_NAO_LIBERADO"}},
        )
        cabecalhos = {"Authorization": f"Bearer {token_admin}"}
        usuarios = self.cliente.get("/usuarios/", headers=cabecalhos).json()
        self.assertTrue(usuarios[0]["email_confirmado_em"])
        liberar = self.cliente.put(
            f"/usuarios/{conta_id}/acesso", headers=cabecalhos, json={"funcao": "enfermagem", "ativo": True},
        )
        self.assertEqual(liberar.status_code, 200)
        self.assertEqual(self.cliente.post("/auth/login", json=login).status_code, 200)

    def test_falhas_de_codigo_valem_so_para_o_desafio_correto(self):
        desafio = self._solicitar()
        self.assertEqual(self._confirmar("a" * 32, "000000").status_code, 422)
        self.assertEqual(self._confirmar(desafio, email="outra@example.com").status_code, 422)
        with Session(self.motor) as sessao:
            self.assertEqual(sessao.get(ConfirmacaoCadastro, self.email).tentativas, 0)
        for _ in range(5):
            self.assertEqual(self._confirmar(desafio, "000000").status_code, 422)
        self.assertEqual(self._confirmar(desafio).status_code, 422)
        with Session(self.motor) as sessao:
            registro = sessao.get(ConfirmacaoCadastro, self.email)
            self.assertEqual(registro.tentativas, 5)
            self.assertIsNone(registro.codigo_mac)
            self.assertIsNone(sessao.scalar(select(Usuario.id)))

    def test_reenvio_preserva_aba_e_aplica_a_cota_do_endereco(self):
        desafio = self._solicitar()
        self.assertEqual(self._solicitar(desafio), desafio)
        self.assertEqual(self.enviar_email.call_count, 1)
        self.relogio.return_value += timedelta(seconds=61)
        self._solicitar()
        self.assertEqual(self.enviar_email.call_count, 1)
        novo = self._solicitar(desafio)
        self.assertNotEqual(novo, desafio)
        self.assertEqual(self._confirmar(desafio, "012345").status_code, 422)

        self.relogio.return_value += timedelta(seconds=61)
        ultimo = self._solicitar(novo)
        self.relogio.return_value += timedelta(seconds=61)
        self.assertEqual(self._solicitar(ultimo), ultimo)
        self.assertEqual(self.enviar_email.call_count, 3)
        self.assertEqual(self._confirmar(ultimo).status_code, 200)

    def test_codigo_e_comprovante_expiram(self):
        desafio = self._solicitar()
        self.relogio.return_value += timedelta(minutes=10)
        self.assertEqual(self._confirmar(desafio).status_code, 422)
        novo_desafio = self._solicitar(desafio)
        confirmacao = self._confirmar(novo_desafio).json()["comprovante_email"]
        self.relogio.return_value += timedelta(minutes=10)
        resposta = self.cliente.post("/auth/criar_conta", json={**self.cadastro, "comprovante_email": confirmacao})
        self.assertEqual(resposta.status_code, 422)

    def test_falha_no_cadastro_reverte_o_consumo_do_comprovante(self):
        desafio = self._solicitar()
        comprovante = self._confirmar(desafio).json()["comprovante_email"]
        dados = {**self.cadastro, "comprovante_email": comprovante}
        with patch("app.auth_routes.gerar_hash", side_effect=SQLAlchemyError("falha simulada")):
            self.assertEqual(self.cliente.post("/auth/criar_conta", json=dados).status_code, 503)
        self.assertEqual(self.cliente.post("/auth/criar_conta", json=dados).status_code, 201)

    def test_endereco_ja_cadastrado_tem_resposta_generica_sem_envio(self):
        with Session(self.motor) as sessao:
            sessao.add(Usuario("Conta antiga", self.email, "hash-ficticio", funcao="consulta"))
            sessao.commit()
        self._solicitar()
        self.enviar_email.assert_not_called()
