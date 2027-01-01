"""Carga transacional de dados fictícios. Nunca apaga ou substitui registros."""

from datetime import datetime, time, timedelta, timezone
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

from sqlalchemy import case, func, select, text
from sqlalchemy.orm import Session

from app.configuracao_portfolio import EMAIL_VISITANTE, SENHA_VISITANTE
from app.security import gerar_hash, verificar_senha
from database.model import (
    Base, CategoriaItem, LocalDestino, Lote, Medicamento, Movimentacao, Usuario,
)


PERFIS_DEMO = (
    ("admin", "Gestão · demonstração", "", True, True),
    ("farmacia", "Ana · farmácia fictícia", "farmaceutico", False, True),
    ("enfermagem", "Bruno · enfermagem fictícia", "enfermagem", False, True),
    ("visitante", "Visitante do portfólio", "consulta", False, True),
    ("pendente", "Conta aguardando liberação", "", False, False),
    ("inativo", "Conta desativada de exemplo", "consulta", False, False),
)


def chave_demo(lote: int, movimento: int) -> str:
    return str(uuid5(NAMESPACE_URL, f"estoque-portfolio/v1/{lote}/{movimento}"))


def conferir_saldos(sessao: Session):
    historico = (
        select(
            Movimentacao.lote_id,
            func.sum(case(
                (Movimentacao.tipo_movimentacao == "entrada", Movimentacao.quantidade),
                else_=-Movimentacao.quantidade,
            )).label("saldo"),
        ).group_by(Movimentacao.lote_id).subquery()
    )
    inconsistentes = sessao.scalar(
        select(func.count()).select_from(Lote)
        .outerjoin(historico, historico.c.lote_id == Lote.id)
        .where(Lote.quantidade != func.coalesce(historico.c.saldo, 0))
    )
    if inconsistentes:
        raise RuntimeError("A demonstração tem saldos diferentes do histórico; nenhum dado foi substituído.")


def semear_portfolio(sessao: Session, senha_equipe: str, agora: datetime | None = None) -> bool:
    """Executar dentro de Session.begin(); o chamador valida o banco de destino."""
    if not 16 <= len(senha_equipe.encode("utf-8")) <= 72:
        raise RuntimeError("Defina uma senha local de equipe entre 16 e 72 bytes.")
    if sessao.bind.dialect.name == "postgresql":
        # Duas inicializações simultâneas não podem criar a mesma carga.
        sessao.execute(text("SELECT pg_advisory_xact_lock(675104201)"))

    marcador = sessao.scalar(select(Movimentacao.id).where(
        Movimentacao.chave_operacao == chave_demo(0, 0)
    ))
    if marcador is not None:
        visitante = sessao.scalar(select(Usuario).where(Usuario.email == EMAIL_VISITANTE))
        if not (
            visitante is not None and visitante.funcao == "consulta"
            and visitante.admin is False and visitante.ativo is True
        ):
            raise RuntimeError("Confira a conta de consulta da demonstração; a carga não altera contas existentes.")
        conferir_saldos(sessao)
        emails_equipe = [
            f"{email}@portfolio.example.com" for email, *_ in PERFIS_DEMO if email != "visitante"
        ]
        for usuario in sessao.scalars(select(Usuario).where(Usuario.email.in_(emails_equipe))):
            if not verificar_senha(senha_equipe, usuario.senha):
                usuario.senha = gerar_hash(senha_equipe)
        return False
    for tabela in Base.metadata.sorted_tables:
        if sessao.execute(select(tabela).limit(1)).first() is not None:
            raise RuntimeError("O banco contém dados alheios à carga. Use um banco de portfólio vazio e migrado.")

    agora = agora or datetime.now(timezone.utc)
    if agora.tzinfo is None:
        raise ValueError("Informe um horário com fuso para gerar a demonstração.")
    hoje = agora.astimezone(ZoneInfo("America/Sao_Paulo")).date()
    instante = agora.astimezone(timezone.utc).replace(tzinfo=None)
    usuarios = {}
    for email, nome, funcao, admin, ativo in PERFIS_DEMO:
        usuario = Usuario(
            nome=nome, email=f"{email}@portfolio.example.com",
            senha=gerar_hash(SENHA_VISITANTE if email == "visitante" else senha_equipe),
            funcao=funcao, admin=admin, ativo=ativo,
        )
        # Pré-criados para a demonstração; não simula uma confirmação real por e-mail.
        sessao.add(usuario)
        usuarios[email] = usuario

    categorias = {}
    for grupo, nomes in (
        ("medicamento", ("Analgésicos", "Antibióticos", "Gastrointestinais", "Soluções", "Anti-hipertensivos")),
        ("material", ("Proteção individual", "Curativos", "Dispositivos", "Higiene")),
    ):
        for nome in nomes:
            categoria = CategoriaItem(grupo=grupo, nome=nome, nome_chave=nome.casefold(), ativo=True)
            sessao.add(categoria)
            categorias[nome] = categoria
    locais = [LocalDestino(nome=nome, nome_chave=nome.casefold(), ativo=True) for nome in (
        "Enfermaria · unidade fictícia", "Pronto atendimento · unidade fictícia",
        "Centro cirúrgico · unidade fictícia", "Ambulatório · unidade fictícia",
    )]
    sessao.add_all(locais)
    sessao.flush()

    medicamentos = [
        ("Dipirona", 500, "mg", "Analgésicos"),
        ("Paracetamol", 750, "mg", "Analgésicos"),
        ("Amoxicilina", 500, "mg", "Antibióticos"),
        ("Cefalexina", 500, "mg", "Antibióticos"),
        ("Omeprazol", 20, "mg", "Gastrointestinais"),
        ("Cloreto de sódio 0,9%", 500, "mL", "Soluções"),
        ("Losartana", 50, "mg", "Anti-hipertensivos"),
        ("Atenolol", 25, "mg", "Anti-hipertensivos"),
    ]
    materiais = [
        ("Luva de procedimento", "par", "tamanho M · não estéril", "Proteção individual"),
        ("Máscara cirúrgica", "unidade", "tripla camada", "Proteção individual"),
        ("Compressa de gaze", "pacote", "7,5 × 7,5 cm · estéril", "Curativos"),
        ("Seringa descartável", "unidade", "10 mL · sem agulha", "Dispositivos"),
        ("Equipo macrogotas", "unidade", "uso único", "Dispositivos"),
        ("Sabonete líquido", "frasco", "500 mL", "Higiene"),
    ]
    itens = []
    for nome, dose, unidade, categoria in medicamentos:
        itens.append(Medicamento(
            grupo="medicamento", nome=nome, dosagem=dose, unidade_dosagem=unidade,
            categoria_id=categorias[categoria].id, descricao="Item fictício para avaliação do portfólio.",
        ))
    for nome, unidade, especificacao, categoria in materiais:
        itens.append(Medicamento(
            grupo="material", nome=nome, unidade_controle=unidade, especificacao=especificacao,
            categoria_id=categorias[categoria].id, descricao="Material fictício para demonstração.",
        ))
    sessao.add_all(itens)
    sessao.flush()

    # Inclui saldo regular, vencido, vencendo hoje, zerado e material sem validade.
    cenarios = [(i, dias) for i, dias in enumerate((180, 365, 120, 90, 45, 30, 240, 150, 365, 365, 240, 400, 210, 300))]
    cenarios.extend(((0, -7), (1, 0), (4, 10), (8, None)))
    for indice, (item_indice, dias_validade) in enumerate(cenarios):
        item = itens[item_indice]
        validade = datetime.combine(hoje + timedelta(days=dias_validade), time.min) if dias_validade is not None else None
        entrada = 120 + indice * 10
        saidas = (30 + indice, 15 + indice)
        if indice == 7:
            saidas = (entrada,)
        lote = Lote(item.id, f"DEMO-{indice + 1:03d}", validade, quantidade=entrada - sum(saidas))
        sessao.add(lote)
        sessao.flush()
        # Entradas históricas antecedem todas as validades. As saídas do lote já
        # vencido ocorreram antes do vencimento; não há operação retroativa na API.
        operacoes = [("entrada", entrada, 90)] + [
            ("saida", quantidade, 45 - pos * 15 if dias_validade == -7 else (2 - pos if indice % 3 == 0 else 20 - pos * 7))
            for pos, quantidade in enumerate(saidas)
        ]
        for pos, (tipo, quantidade, dias_atras) in enumerate(operacoes):
            ator = usuarios["farmacia"] if tipo == "entrada" else usuarios["enfermagem"]
            sessao.add(Movimentacao(
                medicamento_id=item.id, lote_id=lote.id, usuario_id=ator.id,
                chave_operacao=chave_demo(indice, pos), tipo_movimentacao=tipo,
                quantidade=quantidade, data_movimentacao=instante - timedelta(days=dias_atras),
                descricao="Recebimento fictício" if tipo == "entrada" else "Distribuição fictícia para demonstração",
                local_destino_id=locais[indice % len(locais)].id if tipo == "saida" else None,
            ))
    sessao.flush()
    conferir_saldos(sessao)
    return True
