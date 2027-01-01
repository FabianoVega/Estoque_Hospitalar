import os
import unittest
from unittest.mock import patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.limites_auth import LimiteRequisicoes
from app.proxy import configurar_proxy


class TestProxyConfiavel(unittest.TestCase):
    def cliente(self, proxies, origem):
        app = FastAPI()
        with patch.dict(os.environ, {"ESTOQUE_PROXIES_CONFIAVEIS": proxies}):
            configurar_proxy(app)
        limite = LimiteRequisicoes(periodo=60, por_origem=1, total=10)

        @app.post("/login", dependencies=[Depends(limite)])
        def login():
            return {"ok": True}

        return self.enterContext(TestClient(app, client=(origem, 50000)))

    def test_clientes_distintos_por_proxy_confiavel(self):
        cliente = self.cliente("192.0.2.0/28", "192.0.2.2")
        primeiro = {"X-Forwarded-For": "203.0.113.10, 192.0.2.3"}
        segundo = {"X-Forwarded-For": "203.0.113.11, 192.0.2.3"}
        self.assertEqual(cliente.post("/login", headers=primeiro).status_code, 200)
        self.assertEqual(cliente.post("/login", headers=segundo).status_code, 200)
        self.assertEqual(cliente.post("/login", headers=primeiro).status_code, 429)

    def test_endereco_encaminhado_so_e_usado_pelo_proxy_esperado(self):
        for proxies in ("", "192.0.2.2"):
            with self.subTest(proxies=proxies):
                cliente = self.cliente(proxies, "198.51.100.1")
                for ip, esperado in (("203.0.113.10", 200), ("203.0.113.11", 429)):
                    self.assertEqual(cliente.post("/login", headers={"X-Forwarded-For": ip}).status_code, esperado)

    def test_configuracao_nao_aceita_todos_os_enderecos(self):
        for valor in ("*", "0.0.0.0/0", "::/0"):
            with self.subTest(valor=valor), patch.dict(os.environ, {"ESTOQUE_PROXIES_CONFIAVEIS": valor}):
                with self.assertRaisesRegex(RuntimeError, "ESTOQUE_PROXIES_CONFIAVEIS"):
                    configurar_proxy(FastAPI())
