import unittest
from unittest.mock import patch
from datetime import datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException, Response
from sqlalchemy import create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from database.model import (
    Base, Usuario, Medicamento, Lote, Movimentacao, LocalDestino,
    ativar_chaves_estrangeiras
)
from app.schemas import EntradaEstoqueSchema, SaidaEstoqueSchema
from app.dependences import pegar_usuario_atual, exigir_farmaceutico
from app import estoque_routes as rotas
from app import estoque_servico


class TestEstoque(unittest.TestCase):
    def setUp(self):
        self.motor = create_engine("sqlite://", poolclass=StaticPool)
        self.addCleanup(self.motor.dispose)
        self.assertEqual(self.motor.dialect.name, "sqlite")
        self.assertIn(self.motor.url.database, (None, "", ":memory:"))

        event.listen(self.motor, "connect", ativar_chaves_estrangeiras)
        Base.metadata.create_all(self.motor)

        self.sessao = Session(self.motor)
        self.addCleanup(self.sessao.close)

        self.agora = datetime(
            2030, 6, 15, 12,
            tzinfo=ZoneInfo("America/Sao_Paulo")
        )
        relogio = patch.object(
            estoque_servico, "_agora_hospital", return_value=self.agora
        )
        relogio.start()
        self.addCleanup(relogio.stop)

        usuario = Usuario(
            nome="Farmacêutico de teste",
            email="teste@example.invalid",
            senha="hash-ficticio",
            funcao="farmaceutico"
        )
        medicamento = Medicamento(
            nome="Medicamento fictício",
            dosagem=500,
            unidade_dosagem="mg"
        )

        self.sessao.add_all([usuario, medicamento])
        self.sessao.flush()

        lote = Lote(
            medicamento_id=medicamento.id,
            numero_lote="TESTE-A",
            data_validade=datetime.combine(
                self.agora.date() + timedelta(days=30), time.min
            )
        )
        local = LocalDestino(nome="Enfermaria", nome_chave="enfermaria")
        self.sessao.add_all([lote, local])
        self.sessao.commit()

        self.usuario_id = usuario.id
        self.medicamento_id = medicamento.id
        self.lote_id = lote.id
        self.local_id = local.id

    def _movimentar(self, tipo, quantidade, chave=None):
        schema = (
            EntradaEstoqueSchema if tipo == "entrada"
            else SaidaEstoqueSchema
        )
        registrar = (
            rotas.registrar_entrada if tipo == "entrada"
            else rotas.registrar_saida
        )
        dados = schema(
            chave_operacao=chave or uuid4(),
            quantidade=quantidade,
            descricao="Operação fictícia",
            **({"local_destino_id": self.local_id} if tipo == "saida" else {})
        )
        usuario = pegar_usuario_atual(
            payload={"sub": str(self.usuario_id)},
            session=self.sessao
        )
        usuario = exigir_farmaceutico(usuario)
        resposta = Response(status_code=201)
        corpo = registrar(
            dados=dados,
            response=resposta,
            lote_id=self.lote_id,
            session=self.sessao,
            usuario_atual=usuario
        )
        return resposta.status_code, corpo

    def _conferir_estado(self, saldo, movimentacoes):
        self.sessao.expire_all()
        lote = self.sessao.get(Lote, self.lote_id)
        self.assertEqual(lote.quantidade, saldo)
        total = self.sessao.query(Movimentacao).filter(
            Movimentacao.lote_id == self.lote_id
        ).count()
        self.assertEqual(total, movimentacoes)

    def _definir_validade(self, dia):
        lote = self.sessao.get(Lote, self.lote_id)
        lote.data_validade = datetime.combine(dia, time.min)
        self.sessao.commit()

    def test_entrada_reenviada_nao_duplica(self):
        chave = uuid4()
        _, original = self._movimentar("entrada", 20, chave)
        status, repetida = self._movimentar("entrada", 20, chave)
        self.assertEqual(status, 200)
        self.assertEqual(repetida, original)
        self._conferir_estado(20, 1)

    def test_saida_reenviada_nao_duplica(self):
        self._movimentar("entrada", 20)
        chave = uuid4()
        _, original = self._movimentar("saida", 5, chave)
        status, repetida = self._movimentar("saida", 5, chave)
        self.assertEqual(status, 200)
        self.assertEqual(repetida, original)
        self._conferir_estado(15, 2)

    def test_saldo_insuficiente_nao_altera_estoque(self):
        self._movimentar("entrada", 20)
        with self.assertRaises(HTTPException) as erro:
            self._movimentar("saida", 21)
        self.assertEqual(erro.exception.status_code, 409)
        self._conferir_estado(20, 1)

    def test_chave_com_outros_dados_conflita(self):
        chave = uuid4()
        self._movimentar("entrada", 20, chave)
        with self.assertRaises(HTTPException) as erro:
            self._movimentar("entrada", 21, chave)
        self.assertEqual(erro.exception.status_code, 409)
        self._conferir_estado(20, 1)

    def test_lote_vencido_bloqueia_saida(self):
        self._movimentar("entrada", 20)
        self._definir_validade(
            self.agora.date() - timedelta(days=1)
        )
        with self.assertRaises(HTTPException) as erro:
            self._movimentar("saida", 5)
        self.assertEqual(erro.exception.status_code, 409)
        self._conferir_estado(20, 1)

    def test_lote_vence_hoje_permite_com_aviso(self):
        self._movimentar("entrada", 20)
        self._definir_validade(self.agora.date())
        _, corpo = self._movimentar("saida", 5)
        self.assertEqual(corpo["aviso"], "Este lote vence hoje.")
        self._conferir_estado(15, 2)

    def test_falha_commit_nao_deixa_registro_parcial(self):
        with patch.object(
            self.sessao, "commit",
            side_effect=SQLAlchemyError("Falha simulada")
        ):
            with self.assertRaises(HTTPException) as erro:
                self._movimentar("entrada", 20)
        self.assertEqual(erro.exception.status_code, 500)
        self._conferir_estado(0, 0)

    def test_resumo_separa_validade_e_soma_lotes(self):
        self._movimentar("entrada", 10)
        self.sessao.add_all([
            Lote(
                self.medicamento_id, "TESTE-HOJE",
                datetime.combine(self.agora.date(), time.min),
                quantidade=4
            ),
            Lote(
                self.medicamento_id, "TESTE-VENCIDO",
                datetime.combine(
                    self.agora.date() - timedelta(days=1), time.min
                ),
                quantidade=3
            )
        ])
        self.sessao.commit()
        resultado = rotas.consultar_resumo_estoque(
            limite=20, apos_id=None, session=self.sessao,
            usuario_atual=self.sessao.get(Usuario, self.usuario_id)
        )
        item = resultado["itens"][0]
        self.assertEqual(item["quantidade_total"], 17)
        self.assertEqual(item["quantidade_vencida"], 3)
        self.assertEqual(item["quantidade_nao_vencida"], 14)
        self.assertEqual(item["quantidade_vence_hoje"], 4)

    def test_usuario_sem_funcao_nao_passa_na_dependencia(self):
        usuario = self.sessao.get(Usuario, self.usuario_id)
        usuario.funcao = ""
        self.sessao.commit()
        with self.assertRaises(HTTPException) as erro:
            self._movimentar("entrada", 20)
        self.assertEqual(erro.exception.status_code, 403)
        self._conferir_estado(0, 0)

    def test_usuario_inativo_nao_passa_na_dependencia(self):
        usuario = self.sessao.get(Usuario, self.usuario_id)
        usuario.ativo = False
        self.sessao.commit()
        with self.assertRaises(HTTPException) as erro:
            self._movimentar("entrada", 20)
        self.assertEqual(erro.exception.status_code, 403)
        self._conferir_estado(0, 0)




    def test_perfis_liberados_podem_ler_historico(self):
        from inspect import signature

        dependencia = signature(
            rotas.listar_movimentacoes_lote
        ).parameters["usuario_atual"].default.dependency

        self.assertIs(dependencia, pegar_usuario_atual)

        self._movimentar("entrada", 10)

        perfis = [
            (True, ""),
            (False, "farmaceutico"),
            (False, "enfermagem"),
            (False, "consulta")
        ]

        for indice, (admin, funcao) in enumerate(perfis):
            with self.subTest(admin=admin, funcao=funcao):
                conta = Usuario(
                    nome="Leitor fictício",
                    email=f"leitor{indice}@example.com",
                    senha="hash-ficticio",
                    admin=admin,
                    funcao=funcao,
                    ativo=True
                )
                self.sessao.add(conta)
                self.sessao.commit()

                usuario = pegar_usuario_atual(
                    payload={"sub": str(conta.id)},
                    session=self.sessao
                )

                resposta = rotas.listar_movimentacoes_lote(
                    lote_id=self.lote_id,
                    limite=20,
                    antes_id=None,
                    session=self.sessao,
                    usuario_atual=usuario
                )

                self.assertEqual(len(resposta["itens"]), 1)
                self.assertEqual(
                    resposta["itens"][0]["quantidade"], 10
                )

        self._conferir_estado(10, 1)

    def test_historico_bloqueia_conta_sem_liberacao(self):
        for ativo in (False, True):
            with self.subTest(ativo=ativo):
                conta = Usuario(
                    nome="Conta sem acesso",
                    email=f"pendente{ativo}@example.com",
                    senha="hash-ficticio",
                    funcao="consulta" if not ativo else "",
                    ativo=ativo
                )
                self.sessao.add(conta)
                self.sessao.commit()

                with self.assertRaises(HTTPException) as erro:
                    pegar_usuario_atual(
                        payload={"sub": str(conta.id)},
                        session=self.sessao
                    )

                self.assertEqual(
                    erro.exception.status_code, 403
                )

if __name__ == "__main__":
    unittest.main()
