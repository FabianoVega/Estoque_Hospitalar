from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import DateTime, URL, bindparam, create_engine, event, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import auth_routes, security
from app.dependences import pegar_sessao
from app.limites_auth import LimiteRequisicoes, limitar_cadastro
from app.main import app
from database import configuracao


PROJETO = Path(__file__).resolve().parents[1]
REVISAO_DEMO = "5fcdedc4e519"
HASH_FICTICIO = "$2b$12$qw5yDhlpF8OtGmeTXC0JuOVShr5ImSOjjpRtBuUNjLsPzBk0vZl/e"


def migrar_e_conferir(teste, motor):
    alembic = Config(str(PROJETO / "alembic.ini"))
    with patch.object(configuracao, "DATABASE_URL", motor.url):
        command.upgrade(alembic, "head")
        command.check(alembic)
        command.downgrade(alembic, REVISAO_DEMO)

        # Inserir no esquema anterior para testar a atualização com histórico existente.
        with motor.begin() as conexao:
            ids = {}
            for perfil in ("farmaceutico", "admin", "pendente"):
                ids[perfil] = conexao.scalar(text("""
                    INSERT INTO usuarios (nome, email, senha, funcao, admin, ativo)
                    VALUES (:nome, :email, :senha, :funcao, :admin, :ativo) RETURNING id
                """), {
                    "nome": perfil, "email": f"{perfil}@example.com", "senha": HASH_FICTICIO,
                    "funcao": perfil if perfil == "farmaceutico" else "",
                    "admin": perfil == "admin", "ativo": perfil != "pendente",
                })
            ids["medicamento"] = conexao.scalar(text("""
                INSERT INTO medicamentos (nome, dosagem, unidade_dosagem)
                VALUES ('Paracetamol', 500, 'mg') RETURNING id
            """))
            ids["lote"] = conexao.scalar(text("""
                INSERT INTO lotes (medicamento_id, numero_lote, data_validade, quantidade)
                VALUES (:item, 'ANTIGO-001', :validade, 14) RETURNING id
            """).bindparams(bindparam("validade", type_=DateTime())),
                {"item": ids["medicamento"], "validade": datetime.now() + timedelta(days=100)})
            for tipo, quantidade in (("entrada", 20), ("saida", 6)):
                conexao.execute(text("""
                    INSERT INTO movimentacoes (
                        medicamento_id, lote_id, usuario_id, chave_operacao,
                        tipo_movimentacao, quantidade, data_movimentacao
                    ) VALUES (:item, :lote, :ator, :chave, :tipo, :quantidade, :data)
                """).bindparams(bindparam("data", type_=DateTime())), {
                    "item": ids["medicamento"], "lote": ids["lote"], "ator": ids["farmaceutico"],
                    "chave": str(uuid4()), "tipo": tipo, "quantidade": quantidade, "data": datetime.now(),
                })

        command.upgrade(alembic, "head")
        command.check(alembic)
        command.current(alembic, check_heads=True)

    with motor.connect() as conexao:
        teste.assertEqual(conexao.execute(text("""
            SELECT grupo, categoria_id, dosagem, unidade_dosagem FROM medicamentos
        """)).one(), ("medicamento", None, 500.0, "mg"))
        teste.assertEqual(conexao.scalar(text("SELECT quantidade FROM lotes")), 14)
        teste.assertEqual(conexao.execute(text("""
            SELECT tipo_movimentacao, quantidade, local_destino_id FROM movimentacoes ORDER BY id
        """)).all(), [("entrada", 20, None), ("saida", 6, None)])
        teste.assertEqual(conexao.scalar(text(
            "SELECT senha FROM usuarios WHERE id = :id"
        ), {"id": ids["farmaceutico"]}), HASH_FICTICIO)
        if motor.dialect.name == "sqlite":
            teste.assertEqual(conexao.execute(text("PRAGMA foreign_key_check")).all(), [])
    return ids


class TestMigracaoBackend(unittest.TestCase):
    def test_migracao_sqlite_preserva_historico(self):
        with TemporaryDirectory() as pasta:
            motor = create_engine(URL.create("sqlite", database=str(Path(pasta) / "ensaio.db")))
            try:
                migrar_e_conferir(self, motor)
            finally:
                motor.dispose()

    @unittest.skipUnless(
        os.getenv("ESTOQUE_TEST_POSTGRES_OWNER_URL") and os.getenv("ESTOQUE_TEST_POSTGRES_APP_URL"),
        "Configure as URLs do PostgreSQL descartável para validar o banco-alvo.",
    )
    def test_postgres_migracoes_permissoes_e_concorrencia(self):
        proprietario = make_url(os.environ["ESTOQUE_TEST_POSTGRES_OWNER_URL"])
        aplicativo = make_url(os.environ["ESTOQUE_TEST_POSTGRES_APP_URL"])
        self.assertEqual(proprietario.get_backend_name(), "postgresql")
        self.assertEqual(aplicativo.get_backend_name(), "postgresql")
        self.assertTrue((proprietario.database or "").startswith("estoque_teste_"))
        self.assertEqual((proprietario.host, proprietario.port, proprietario.database),
                         (aplicativo.host, aplicativo.port, aplicativo.database))
        self.assertNotEqual(proprietario.username, aplicativo.username)
        motor = create_engine(proprietario, hide_parameters=True)
        app_motor = create_engine(aplicativo, hide_parameters=True, connect_args={
            "connect_timeout": 5, "options": "-c statement_timeout=10000",
        })
        self.addCleanup(motor.dispose)
        self.addCleanup(app_motor.dispose)
        with motor.connect() as conexao:
            self.assertEqual(conexao.scalar(text("SELECT current_database()")), proprietario.database)
            self.assertEqual(inspect(conexao).get_table_names(schema="public"), [])
        ids = migrar_e_conferir(self, motor)
        papel = motor.dialect.identifier_preparer.quote_identifier(aplicativo.username)
        concessoes = (PROJETO / "database" / "permissoes_postgres.sql").read_text(encoding="utf-8")
        with motor.connect().execution_options(isolation_level="AUTOCOMMIT") as conexao:
            conexao.exec_driver_sql(f"GRANT UPDATE ON usuarios, movimentacoes TO {papel}")
            conexao.exec_driver_sql(concessoes.replace(':"papel"', papel))

        def sessao_teste():
            with Session(app_motor) as sessao:
                yield sessao

        self.enterContext(patch.dict(app.dependency_overrides, {pegar_sessao: sessao_teste}))
        self.enterContext(patch.object(security, "SECRET_KEY", secrets.token_urlsafe(48)))
        cliente = self.enterContext(TestClient(app))
        tokens = {}

        def entrar(perfil, status=200):
            resposta = cliente.post("/auth/login", json={"email": f"{perfil}@example.com", "senha": "123"})
            self.assertEqual(resposta.status_code, status, resposta.text)
            if status == 200:
                tokens[perfil] = resposta.json()["access_token"]

        entrar("farmaceutico")
        entrar("admin")
        entrar("pendente", 403)

        def cabecalho(perfil):
            return {"Authorization": f"Bearer {tokens[perfil]}"}

        def postar(recurso, perfil, dados, status=201):
            resposta = cliente.post(recurso, headers=cabecalho(perfil), json=dados)
            self.assertEqual(resposta.status_code, status, resposta.text)
            return resposta.json()

        resposta = cliente.put(
            f"/usuarios/{ids['pendente']}/acesso", headers=cabecalho("admin"),
            json={"ativo": True, "funcao": "enfermagem"},
        )
        self.assertEqual(resposta.status_code, 200, resposta.text)
        entrar("pendente")
        destino = postar("/cadastros/locais-destino", "admin", {"nome": "Enfermaria"})
        categoria = postar("/cadastros/categorias", "admin", {"grupo": "material", "nome": "Luvas"})
        material = postar("/estoque/materiais", "farmaceutico", {
            "nome": "Luva M", "categoria_id": categoria["id"], "unidade_controle": "par",
        })
        lote = postar(f"/estoque/itens/{material['id']}/lotes", "farmaceutico", {"numero_lote": "A"})
        endereco = f"/estoque/lotes/{lote['id']}"
        postar(f"{endereco}/entradas", "farmaceutico", {"chave_operacao": str(uuid4()), "quantidade": 10})

        def enviar_concorrentes(rota, perfil, dados):
            barreira = Barrier(2, timeout=5)

            def sincronizar(cursor_conn, cursor, instrucao, *args):
                if "FOR NO KEY UPDATE" in instrucao:
                    barreira.wait()

            def enviar(payload):
                return cliente.post(
                    rota, headers=cabecalho(perfil), json=payload,
                )

            event.listen(app_motor, "before_cursor_execute", sincronizar)
            try:
                with ThreadPoolExecutor(max_workers=2) as executor:
                    return list(executor.map(enviar, dados, timeout=20))
            finally:
                event.remove(app_motor, "before_cursor_execute", sincronizar)

        saida = {"quantidade": 7, "local_destino_id": destino["id"]}
        rota_saida = f"{endereco}/saidas"
        disputa = enviar_concorrentes(
            rota_saida, "pendente", [{**saida, "chave_operacao": str(uuid4())} for _ in range(2)],
        )
        self.assertEqual(sorted(r.status_code for r in disputa), [201, 409], [r.text for r in disputa])
        repeticao = {**saida, "quantidade": 1, "chave_operacao": str(uuid4())}
        reenvios = enviar_concorrentes(rota_saida, "pendente", [repeticao, repeticao])
        self.assertEqual(sorted(r.status_code for r in reenvios), [200, 201], [r.text for r in reenvios])
        self.assertEqual(reenvios[0].json(), reenvios[1].json())

        resposta = cliente.patch(
            f"/cadastros/locais-destino/{destino['id']}/ativo", headers=cabecalho("admin"), json={"ativo": False},
        )
        self.assertEqual(resposta.status_code, 200, resposta.text)
        self.assertEqual(postar(f"{endereco}/saidas", "pendente", repeticao, 200), reenvios[0].json())

        with motor.connect() as conexao:
            saldo = conexao.scalar(text("SELECT quantidade FROM lotes WHERE id = :id"), {"id": lote["id"]})
            self.assertEqual(saldo, 2)
            self.assertEqual(conexao.scalar(text("""
                SELECT count(*) FROM movimentacoes WHERE lote_id = :id
            """), {"id": lote["id"]}), 3)
            self.assertEqual(conexao.scalar(text("SELECT count(*) FROM auditoria_acessos")), 1)

        original = next(resposta.json() for resposta in disputa if resposta.status_code == 201)
        rota_estorno = f"/estoque/movimentacoes/{original['id']}/estorno"
        tentativas = [
            {"chave_operacao": str(uuid4()), "motivo": "Correção concorrente do lançamento"} for _ in range(2)
        ]
        estornos = enviar_concorrentes(rota_estorno, "farmaceutico", tentativas)
        self.assertEqual(sorted(r.status_code for r in estornos), [201, 409], [r.text for r in estornos])
        indice = next(i for i, resposta in enumerate(estornos) if resposta.status_code == 201)
        registrado = estornos[indice].json()
        self.assertEqual(registrado["estorno_de_id"], original["id"])
        self.assertEqual(postar(rota_estorno, "farmaceutico", tentativas[indice], 200), registrado)
        with motor.connect() as conexao:
            self.assertEqual(conexao.scalar(text("SELECT quantidade FROM lotes WHERE id = :id"), {"id": lote["id"]}), 9)
            self.assertEqual(conexao.scalar(text(
                "SELECT count(*) FROM movimentacoes WHERE estorno_de_id = :id"
            ), {"id": original["id"]}), 1)

        for comando in (
            "UPDATE movimentacoes SET descricao = 'alterado' WHERE false",
            "DELETE FROM auditoria_acessos WHERE false",
            "UPDATE usuarios SET admin = true WHERE false",
        ):
            with self.assertRaises(DBAPIError) as erro, app_motor.begin() as conexao:
                conexao.exec_driver_sql(comando)
            self.assertEqual(erro.exception.orig.sqlstate, "42501")

        with patch.object(configuracao, "DATABASE_URL", motor.url):
            with self.assertRaisesRegex(RuntimeError, "reversão descartaria dados"):
                command.downgrade(Config(str(PROJETO / "alembic.ini")), REVISAO_DEMO)

        self._conferir_confirmacao_concorrente(cliente, app_motor, cabecalho("admin"))

    def _conferir_confirmacao_concorrente(self, cliente, app_motor, admin):
        def concorrentes(rota, dados, operacao):
            barreira = Barrier(2, timeout=5)

            def sincronizar(conexao, cursor, instrucao, *args):
                if instrucao.startswith(operacao + " confirmacoes_cadastro") and "RETURNING" in instrucao:
                    barreira.wait()

            def enviar(_):
                return cliente.post(rota, json=dados)

            event.listen(app_motor, "before_cursor_execute", sincronizar)
            try:
                with ThreadPoolExecutor(max_workers=2) as executor:
                    return list(executor.map(enviar, range(2), timeout=20))
            finally:
                event.remove(app_motor, "before_cursor_execute", sincronizar)

        email = "confirmacao-concorrente@example.com"
        with (
            patch.object(auth_routes, "confirmacao_email_habilitada", return_value=True),
            patch.object(auth_routes, "carregar_configuracao_smtp"),
            patch.object(auth_routes, "enviar_codigo_cadastro") as enviar_email,
            patch.dict(app.dependency_overrides, {limitar_cadastro: LimiteRequisicoes(60, 10, 10)}),
        ):
            pedido = cliente.post("/auth/cadastro/enviar_codigo", json={"email": email})
            self.assertEqual(pedido.status_code, 202)
            enviar_email.assert_called_once()
            respostas = concorrentes("/auth/cadastro/confirmar_email", {
                "email": email, "desafio": pedido.json()["desafio"], "codigo": enviar_email.call_args.args[2],
            }, "UPDATE")
            self.assertEqual(sorted(item.status_code for item in respostas), [200, 422])
            comprovante = next(item.json()["comprovante_email"] for item in respostas if item.status_code == 200)
            respostas = concorrentes("/auth/criar_conta", {
                "email": email, "nome": "Conta concorrente de ensaio", "senha": "Ficticia!123", "comprovante_email": comprovante,
            }, "DELETE FROM")
            self.assertEqual(sorted(item.status_code for item in respostas), [201, 422])
            usuarios = cliente.get("/usuarios/", headers=admin)
            self.assertEqual(usuarios.status_code, 200)
            conta = [u for u in usuarios.json() if u["email"] == email]
            self.assertEqual(len(conta), 1)
            self.assertIsNotNone(conta[0]["email_confirmado_em"])
            self.assertFalse(conta[0]["ativo"])
