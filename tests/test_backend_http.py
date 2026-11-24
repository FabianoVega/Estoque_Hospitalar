import os
import secrets
import unittest
from datetime import date, timedelta
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import security
from app.dependences import pegar_sessao
from app.limites_auth import LimiteRequisicoes, limitar_login
from app.main import app
from database.configuracao import carregar_url_banco
from database.model import AuditoriaAcesso, Base, Usuario, ativar_chaves_estrangeiras


class TestBackendHTTP(unittest.TestCase):
    def setUp(self):
        self.motor = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.addCleanup(self.motor.dispose)
        event.listen(self.motor, "connect", ativar_chaves_estrangeiras)
        Base.metadata.create_all(self.motor)
        self.enterContext(patch.object(security, "SECRET_KEY", secrets.token_urlsafe(48)))
        self.ids = {}
        with Session(self.motor) as sessao:
            for perfil in ("admin", "farmaceutico", "enfermagem", "consulta", "pendente"):
                # Hash legado da senha fictícia 123.
                usuario = Usuario(
                    nome=perfil,
                    email=f"{perfil}@example.com",
                    senha="$2b$12$qw5yDhlpF8OtGmeTXC0JuOVShr5ImSOjjpRtBuUNjLsPzBk0vZl/e",
                    admin=perfil == "admin",
                    funcao=perfil if perfil not in ("admin", "pendente") else "",
                    ativo=perfil != "pendente",
                )
                sessao.add(usuario)
                sessao.flush()
                self.ids[perfil] = usuario.id
            sessao.commit()

        def sessao_de_teste():
            with Session(self.motor) as sessao:
                yield sessao

        self.enterContext(patch.dict(app.dependency_overrides, {pegar_sessao: sessao_de_teste}))
        self.cliente = self.enterContext(TestClient(app))
        self.tokens = {
            perfil: security.criar_token(usuario_id) for perfil, usuario_id in self.ids.items()
        }

    def _requisitar(self, metodo, caminho, perfil=None, **opcoes):
        headers = {"Authorization": f"Bearer {self.tokens[perfil]}"} if perfil else {}
        return self.cliente.request(metodo, caminho, headers=headers, **opcoes)

    def _enviar(self, metodo, caminho, perfil, dados, status):
        resposta = self._requisitar(metodo, caminho, perfil, json=dados)
        self.assertEqual(resposta.status_code, status, resposta.text)
        return resposta.json() if resposta.content else None

    def _categoria(self, nome, grupo):
        return self._enviar("POST", "/cadastros/categorias", "admin", {"nome": nome, "grupo": grupo}, 201)

    def _destino(self, nome):
        return self._enviar("POST", "/cadastros/locais-destino", "admin", {"nome": nome}, 201)["id"]

    def test_perfis_tambem_sao_verificados_nas_rotas_http(self):
        for perfil in (None, "pendente", "admin", "farmaceutico", "enfermagem", "consulta"):
            leitura = 401 if perfil is None else 403 if perfil == "pendente" else 200
            falha = 401 if perfil is None else 403
            with self.subTest(perfil=perfil):
                for caminho in ("/estoque/itens", "/estoque/medicamentos", "/estoque/resumo", "/cadastros/categorias"):
                    resposta = self._requisitar("GET", caminho, perfil)
                    self.assertEqual(resposta.status_code, leitura, resposta.text)
                for recurso, permitido in (
                    ("entradas", perfil == "farmaceutico"),
                    ("saidas", perfil in ("farmaceutico", "enfermagem")),
                ):
                    dados = {"chave_operacao": str(uuid4()), "quantidade": 1}
                    if recurso == "saidas":
                        dados["local_destino_id"] = 1
                    self._enviar(
                        "POST", f"/estoque/lotes/999/{recurso}", perfil, dados, 404 if permitido else falha
                    )
                self._enviar(
                    "POST", "/estoque/adicionar_medicamento", perfil,
                    {"nome": "Paracetamol", "dosagem": 500, "unidade_dosagem": "mg"},
                    201 if perfil == "farmaceutico" else falha,
                )
                self._enviar(
                    "POST", "/cadastros/locais-destino", perfil, {"nome": "Recepção"},
                    201 if perfil == "admin" else falha,
                )
                resposta = self._requisitar("GET", "/usuarios/", perfil)
                self.assertEqual(resposta.status_code, 200 if perfil == "admin" else falha)
                self.assertNotIn("senha", resposta.text)

    def test_material_categoria_filtros_e_movimentacao_com_destino(self):
        categoria = self._categoria("Luvas", "material")
        categoria_medicamento = self._categoria("Comprimidos", "medicamento")
        self._enviar("POST", "/cadastros/categorias", "admin", {"nome": " luvas ", "grupo": "material"}, 409)
        dados = {
            "nome": "Luva de procedimento",
            "categoria_id": categoria["id"],
            "unidade_controle": "par",
            "especificacao": "Tamanho M",
        }
        material = self._enviar("POST", "/estoque/materiais", "farmaceutico", dados, 201)
        self.assertIsNone(material["dosagem"])
        self._enviar("POST", "/estoque/materiais", "farmaceutico", dados, 409)
        self._enviar("POST", "/estoque/materiais", "farmaceutico", {**dados, "especificacao": "Tamanho P"}, 201)
        self._enviar(
            "POST", "/estoque/materiais", "farmaceutico",
            {**dados, "categoria_id": categoria_medicamento["id"]}, 422,
        )
        self._enviar(
            "PATCH", f"/cadastros/categorias/{categoria['id']}/ativo", "admin", {"ativo": False}, 200
        )
        self._enviar("POST", "/estoque/materiais", "farmaceutico", {**dados, "nome": "Outra luva"}, 422)
        resultado = self._requisitar(
            "GET", "/estoque/itens", "consulta",
            params={"grupo": "material", "categoria_id": categoria["id"], "nome": "procedimento"},
        )
        self.assertEqual(len(resultado.json()), 2)
        self.assertEqual(self._requisitar("GET", "/estoque/medicamentos", "consulta").json(), [])

        lotes = f"/estoque/itens/{material['id']}/lotes"
        lote = self._enviar("POST", lotes, "farmaceutico", {"numero_lote": "LUV-001"}, 201)
        self.assertIsNone(lote["data_validade"])
        base = f"/estoque/lotes/{lote['id']}"
        self._enviar(
            "POST", f"{base}/entradas", "farmaceutico", {"quantidade": 20, "chave_operacao": str(uuid4())}, 201
        )
        destino = self._destino("Enfermaria")
        outro_destino = self._destino("Recepção")
        operacao = {"quantidade": 5, "chave_operacao": str(uuid4())}
        saidas = f"{base}/saidas"
        self._enviar("POST", saidas, "enfermagem", operacao, 422)
        self._enviar("POST", saidas, "enfermagem", {**operacao, "local_destino_id": 999}, 422)
        operacao["local_destino_id"] = destino
        primeira = self._enviar("POST", saidas, "enfermagem", operacao, 201)
        self.assertEqual(primeira["local_destino"], "Enfermaria")
        self.assertIsNone(primeira["aviso"])
        self._enviar("POST", saidas, "enfermagem", {**operacao, "local_destino_id": outro_destino}, 409)
        self._enviar("POST", saidas, "farmaceutico", operacao, 409)
        self._enviar("PATCH", f"/cadastros/locais-destino/{destino}/ativo", "admin", {"ativo": False}, 200)
        self.assertEqual(self._enviar("POST", saidas, "enfermagem", operacao, 200), primeira)
        self._enviar("POST", saidas, "enfermagem", {**operacao, "chave_operacao": str(uuid4())}, 422)
        historico = self._requisitar("GET", f"{base}/movimentacoes", "consulta").json()["itens"]
        self.assertEqual([item["local_destino"] for item in historico], ["Enfermaria", None])
        resumo = self._requisitar("GET", "/estoque/resumo?grupo=material", "consulta").json()["itens"]
        self.assertEqual(resumo[0]["quantidade_nao_vencida"], 15)
        self.assertEqual(resumo[0]["unidade_controle"], "par")

    def test_medicamento_mantem_validade_e_protege_ficha_com_vinculos(self):
        dados = {"nome": "Paracetamol", "dosagem": 500, "unidade_dosagem": "mg"}
        item = self._enviar("POST", "/estoque/adicionar_medicamento", "farmaceutico", dados, 201)
        medicamento = f"/estoque/medicamentos/{item['id']}"
        self._enviar("POST", f"{medicamento}/lotes", "farmaceutico", {"numero_lote": "A"}, 422)
        lote = self._enviar(
            "POST", f"{medicamento}/lotes", "farmaceutico",
            {"numero_lote": "A", "data_validade": (date.today() + timedelta(days=30)).isoformat()}, 201,
        )
        self._enviar("PUT", medicamento, "farmaceutico", {**dados, "dosagem": 750}, 409)
        self._enviar("DELETE", medicamento, "farmaceutico", None, 409)
        self._enviar(
            "POST", f"/estoque/lotes/{lote['id']}/entradas", "farmaceutico",
            {"quantidade": 10, "chave_operacao": str(uuid4())}, 201,
        )
        self._enviar("PUT", medicamento, "farmaceutico", {**dados, "descricao": "mudança"}, 409)
        categoria = self._categoria("Comprimidos", "medicamento")
        self._enviar("PUT", medicamento, "farmaceutico", {**dados, "categoria_id": categoria["id"]}, 200)
        item = self._enviar("PUT", medicamento, "farmaceutico", dados, 200)
        self.assertEqual(item["categoria_id"], categoria["id"])

    def test_aprovacao_e_desativacao_auditam_em_transacao_unica(self):
        usuario_id = self.ids["pendente"]
        caminho = f"/usuarios/{usuario_id}/acesso"
        liberacao = {"funcao": "consulta", "ativo": True}
        self._enviar("PUT", caminho, "farmaceutico", liberacao, 403)
        self._enviar("PUT", f"/usuarios/{self.ids['admin']}/acesso", "admin", liberacao, 409)
        self._enviar("PUT", caminho, "admin", {**liberacao, "admin": True}, 422)

        def falhar_na_auditoria(conn, cursor, instrucao, *args):
            if instrucao.startswith("INSERT INTO auditoria_acessos"):
                raise SQLAlchemyError("valor privado de teste")

        event.listen(self.motor, "before_cursor_execute", falhar_na_auditoria)
        try:
            with self.assertLogs("estoque.requisicoes", level="ERROR") as logs:
                resposta = self._requisitar("PUT", caminho, "admin", json=liberacao)
            self.assertEqual(resposta.status_code, 503)
            self.assertEqual(resposta.headers["X-Request-ID"], resposta.json()["codigo_atendimento"])
            self.assertNotIn("valor privado", resposta.text + "".join(logs.output))
            self.assertEqual(self._requisitar("GET", "/estoque/itens", "pendente").status_code, 403)
        finally:
            event.remove(self.motor, "before_cursor_execute", falhar_na_auditoria)

        self._enviar("PUT", caminho, "admin", liberacao, 200)
        self._enviar("PUT", caminho, "admin", liberacao, 200)
        self.assertEqual(self._requisitar("GET", "/estoque/itens", "pendente").status_code, 200)
        self._enviar("PUT", caminho, "admin", {**liberacao, "ativo": False}, 200)
        self.assertEqual(self._requisitar("GET", "/estoque/itens", "pendente").status_code, 403)
        with Session(self.motor) as sessao:
            eventos = sessao.scalars(select(AuditoriaAcesso).order_by(AuditoriaAcesso.id)).all()
            self.assertEqual(len(eventos), 2)
            self.assertEqual(eventos[0].administrador_id, self.ids["admin"])
            self.assertEqual(eventos[0].usuario_id, usuario_id)
            self.assertEqual((eventos[0].funcao_anterior, eventos[0].funcao_nova), ("", "consulta"))
            self.assertEqual([(item.ativo_anterior, item.ativo_novo) for item in eventos], [(False, True), (True, False)])

    def test_login_limita_tentativas_e_preserva_resposta_de_pendencia(self):
        self.enterContext(patch.dict(
            app.dependency_overrides, {limitar_login: LimiteRequisicoes(60, 2, 4)}
        ))
        dados = {"email": "pendente@example.com", "senha": "123"}
        with patch("app.limites_auth.monotonic", return_value=100) as relogio:
            invalido = self.cliente.post("/auth/login", json={**dados, "senha": "errada"})
            self.assertEqual(invalido.status_code, 401)
            pendente = self.cliente.post("/auth/login", json=dados)
            self.assertEqual(pendente.status_code, 403)
            self.assertEqual(pendente.json(), {"detail": {"codigo": "ACESSO_NAO_LIBERADO"}})
            bloqueado = self.cliente.post("/auth/login", json=dados)
            self.assertEqual(bloqueado.status_code, 429)
            self.assertEqual(bloqueado.headers["Retry-After"], "60")
            relogio.return_value = 161
            login = self.cliente.post("/auth/login", json={**dados, "email": "consulta@example.com"})
            self.assertEqual(login.status_code, 200)
            self.assertIn("access_token", login.json())
            self.assertEqual(login.headers["Cache-Control"], "no-store")

    def test_cadastro_publico_rejeita_privilegios_e_oculta_chave_extra(self):
        dados = {"nome": "Conta Nova", "email": "cadastro@example.com", "senha": "Senha-de-teste1!"}
        for extra in ("admin", "ativo", "funcao", "valor privado de teste"):
            resposta = self.cliente.post("/auth/criar_conta", json={**dados, extra: True})
            self.assertEqual(resposta.status_code, 422)
            self.assertNotIn(dados["senha"], resposta.text)
            self.assertNotIn(extra, resposta.text)


class TestConfiguracaoHTTP(unittest.TestCase):
    def test_url_invalida_tem_mensagem_sem_valor_da_configuracao(self):
        with patch.dict(os.environ, {"DATABASE_URL": "configuracao-privada-ficticia"}):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL") as erro:
                carregar_url_banco()
        self.assertNotIn("configuracao-privada-ficticia", str(erro.exception))

    def test_servidor_recusa_chave_jwt_fraca_sem_expo_la(self):
        with patch.object(security, "SECRET_KEY", "chave-fraca-ficticia"):
            with self.assertRaisesRegex(RuntimeError, "SECRET_KEY") as erro:
                with TestClient(app):
                    self.fail("A aplicação iniciou com uma chave rejeitada.")
        self.assertNotIn("chave-fraca-ficticia", str(erro.exception))
