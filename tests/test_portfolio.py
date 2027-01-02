import os
import secrets
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import security
from app.configuracao_portfolio import EMAIL_VISITANTE, SENHA_VISITANTE, validar_destino_portfolio
from app.dados_portfolio import conferir_saldos, semear_portfolio
from app.dependences import pegar_sessao
from app.limites_auth import LimiteRequisicoes, limitar_login
from app.main import app
from database.model import Base, Lote, Medicamento, Movimentacao, Usuario, ativar_chaves_estrangeiras


SENHA_EQUIPE = "Equipe-Ficticia-123!"
AGORA = datetime(2032, 6, 15, 15, tzinfo=timezone.utc)


class TestPortfolio(unittest.TestCase):
    def setUp(self):
        self.motor = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.addCleanup(self.motor.dispose)
        event.listen(self.motor, "connect", ativar_chaves_estrangeiras)
        Base.metadata.create_all(self.motor)
        self.enterContext(patch.dict(os.environ, {"ESTOQUE_PORTFOLIO": "1", "CADASTRO_CONFIRMAR_EMAIL": "0"}))

    def semear(self):
        with Session(self.motor) as sessao, sessao.begin():
            return semear_portfolio(sessao, SENHA_EQUIPE, AGORA)

    def cliente(self):
        def sessao_teste():
            with Session(self.motor) as sessao:
                yield sessao
        self.enterContext(patch.object(security, "SECRET_KEY", secrets.token_urlsafe(48)))
        # Este teste HTTP usa SQLite descartável; a proteção de destino é testada abaixo.
        self.enterContext(patch("app.main.validar_destino_portfolio"))
        self.enterContext(patch.dict(app.dependency_overrides, {
            pegar_sessao: sessao_teste,
            limitar_login: LimiteRequisicoes(60, 100, 100),
        }))
        return self.enterContext(TestClient(app))

    def test_destino_exige_ativacao_e_banco_exato(self):
        validar_destino_portfolio(make_url("postgresql://postgres@localhost/estoque_portfolio"))
        for url in ("postgresql://postgres@localhost/estoque_dev", "postgresql://postgres@localhost/estoque_homologacao", "sqlite://"):
            with self.subTest(url=url), self.assertRaises(RuntimeError):
                validar_destino_portfolio(make_url(url))
        with patch.dict(os.environ, {"ESTOQUE_PORTFOLIO": "0"}), self.assertRaises(RuntimeError):
            validar_destino_portfolio(make_url("postgresql://postgres@localhost/estoque_portfolio"))

    def test_carga_tem_saldos_conciliados_e_cenarios_de_validade(self):
        self.assertTrue(self.semear())
        with Session(self.motor) as sessao:
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Usuario)), 6)
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Medicamento)), 14)
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Lote)), 18)
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Movimentacao)), 53)
            conferir_saldos(sessao)
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Lote).where(Lote.quantidade == 0)), 1)
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Lote).where(Lote.data_validade.is_(None))), 1)
            for lote in sessao.scalars(select(Lote).where(Lote.data_validade.is_not(None))):
                ultimo = sessao.scalar(select(func.max(Movimentacao.data_movimentacao)).where(Movimentacao.lote_id == lote.id))
                self.assertLessEqual(ultimo.date(), lote.data_validade.date())
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Movimentacao).where(
                Movimentacao.tipo_movimentacao == "saida", Movimentacao.local_destino_id.is_(None),
            )), 0)

    def test_reexecutar_preserva_registros_e_nao_duplica(self):
        self.semear()
        with Session(self.motor) as sessao, sessao.begin():
            item = sessao.scalar(select(Medicamento).limit(1))
            item.descricao = "Observação da apresentação"
        self.assertFalse(self.semear())
        with Session(self.motor) as sessao:
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Movimentacao)), 53)
            self.assertEqual(sessao.scalar(select(Medicamento.descricao).order_by(Medicamento.id).limit(1)), "Observação da apresentação")

    def test_renovacao_da_senha_da_equipe_preserva_carga_e_visitante(self):
        self.assertTrue(self.semear())
        senha_nova = secrets.token_urlsafe(30)
        with Session(self.motor) as sessao, sessao.begin():
            self.assertFalse(semear_portfolio(sessao, senha_nova, AGORA))
        with Session(self.motor) as sessao:
            farmacia = sessao.scalar(select(Usuario).where(Usuario.email == "farmacia@portfolio.example.com"))
            self.assertTrue(security.verificar_senha(senha_nova, farmacia.senha))
            self.assertFalse(security.verificar_senha(SENHA_EQUIPE, farmacia.senha))
            visitante = sessao.scalar(select(Usuario).where(Usuario.email == EMAIL_VISITANTE))
            self.assertTrue(security.verificar_senha(SENHA_VISITANTE, visitante.senha))
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Movimentacao)), 53)

    def test_banco_com_dados_desconhecidos_e_recusado(self):
        with Session(self.motor) as sessao, sessao.begin():
            sessao.add(Usuario("Existente", "existente@example.com", "hash-ficticio"))
        with self.assertRaisesRegex(RuntimeError, "dados alheios"), Session(self.motor) as sessao, sessao.begin():
            semear_portfolio(sessao, SENHA_EQUIPE, AGORA)
        with Session(self.motor) as sessao:
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Usuario)), 1)

    def test_falha_na_carga_reverte_a_transacao_inteira(self):
        with patch("app.dados_portfolio.conferir_saldos", side_effect=RuntimeError("Falha simulada")):
            with self.assertRaisesRegex(RuntimeError, "Falha simulada"):
                self.semear()
        with Session(self.motor) as sessao:
            for tabela in Base.metadata.sorted_tables:
                self.assertEqual(sessao.scalar(select(func.count()).select_from(tabela)), 0)

    def test_visitante_entra_pelo_login_normal_e_so_consulta(self):
        self.semear()
        cliente = self.cliente()
        cadastro = cliente.post("/auth/criar_conta", json={
            "nome": "Conta no portfólio", "email": "conta-nova@example.com", "senha": "SenhaFicticia9!",
        })
        self.assertEqual(cadastro.status_code, 403)
        with Session(self.motor) as sessao:
            self.assertEqual(sessao.scalar(select(func.count()).select_from(Usuario)), 6)

        apresentacao = cliente.get("/apresentacao")
        self.assertEqual(apresentacao.status_code, 200)
        self.assertEqual(apresentacao.json(), {"demonstracao": True, "email": EMAIL_VISITANTE, "senha": SENHA_VISITANTE})
        self.assertEqual(apresentacao.headers["cache-control"], "no-store")
        login = cliente.post("/auth/login", json={"email": EMAIL_VISITANTE, "senha": SENHA_VISITANTE})
        self.assertEqual(login.status_code, 200, login.text)
        cabecalho = {"Authorization": f"Bearer {login.json()['access_token']}"}
        for caminho in ("/auth/me", "/estoque/itens", "/estoque/lotes", "/estoque/resumo", "/estoque/lotes/1/movimentacoes"):
            resposta = cliente.get(caminho, headers=cabecalho)
            self.assertEqual(resposta.status_code, 200, resposta.text)
        self.assertEqual(cliente.get("/usuarios/", headers=cabecalho).status_code, 403)
        for caminho, corpo in (
            ("/estoque/lotes/1/entradas", {"chave_operacao": secrets.token_hex(16), "quantidade": 1}),
            ("/estoque/lotes/1/saidas", {"chave_operacao": secrets.token_hex(16), "quantidade": 1, "local_destino_id": 1}),
            ("/cadastros/locais-destino", {"nome": "Destino indevido"}),
        ):
            self.assertEqual(cliente.post(caminho, json=corpo, headers=cabecalho).status_code, 403)

    def test_alterar_perfil_do_visitante_bloqueia_inclusive_token_anterior(self):
        self.semear()
        cliente = self.cliente()
        with Session(self.motor) as sessao:
            visitante_id = sessao.scalar(select(Usuario.id).where(Usuario.email == EMAIL_VISITANTE))
        token = security.criar_token(visitante_id)
        for funcao, admin in (("farmaceutico", False), ("consulta", True)):
            with Session(self.motor) as sessao, sessao.begin():
                visitante = sessao.get(Usuario, visitante_id)
                visitante.funcao, visitante.admin = funcao, admin
            self.assertEqual(cliente.get("/apresentacao").status_code, 503)
            self.assertEqual(cliente.post("/auth/login", json={"email": EMAIL_VISITANTE, "senha": SENHA_VISITANTE}).status_code, 403)
            self.assertEqual(cliente.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code, 403)

    def test_ambiente_comum_nao_anuncia_credencial(self):
        with patch.dict(os.environ, {"ESTOQUE_PORTFOLIO": "0"}):
            resposta = self.cliente().get("/apresentacao")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"demonstracao": False})


if __name__ == "__main__":
    unittest.main()
