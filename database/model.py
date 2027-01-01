from sqlalchemy import UniqueConstraint, create_engine, Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text, event, Index, text, true
from sqlalchemy.orm import declarative_base
from sqlalchemy import CheckConstraint, ForeignKeyConstraint
from database.configuracao import DATABASE_URL

# conexão do banco
db = create_engine(DATABASE_URL, hide_parameters=True, pool_pre_ping=True)


def ativar_chaves_estrangeiras(conexao, registro):
    autocommit_anterior = conexao.autocommit
    conexao.autocommit = True
    cursor = conexao.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()
        conexao.autocommit = autocommit_anterior

if db.dialect.name == "sqlite":
    event.listen(
        db,
        "connect",
        ativar_chaves_estrangeiras
    )

Base = declarative_base()

# tabelas a serem criadas
#usuario
#medicamentos
#lote
#movimentações

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    senha = Column(String(100), nullable=False)
    admin = Column(Boolean, default=False)
    funcao = Column(String(100), nullable=False)
    ativo = Column(Boolean, default=True)
    email_confirmado_em = Column(DateTime, nullable=True)

    def __init__(self, nome, email, senha, admin=False, funcao="", ativo=True):
        self.nome = nome
        self.email = email
        self.senha = senha
        self.admin = admin
        self.funcao = funcao
        self.ativo = ativo 


class ConfirmacaoCadastro(Base):
    __tablename__ = "confirmacoes_cadastro"
    __table_args__ = (
        CheckConstraint("tentativas BETWEEN 0 AND 5", name="ck_cadastro_tentativas"),
        CheckConstraint("envios BETWEEN 1 AND 3", name="ck_cadastro_envios"),
    )

    email = Column(String(100), primary_key=True)
    desafio = Column(String(32), nullable=False)
    codigo_mac = Column(String(64), nullable=True)
    comprovante_mac = Column(String(64), nullable=True)
    criado_na_janela_em = Column(DateTime, nullable=False)
    reenviar_apos = Column(DateTime, nullable=False)
    expira_em = Column(DateTime, nullable=False, index=True)
    confirmado_em = Column(DateTime, nullable=True)
    tentativas = Column(Integer, nullable=False)
    envios = Column(Integer, nullable=False)

SALDO_MAXIMO = 2_147_483_647


class CategoriaItem(Base):
    __tablename__ = "categorias_itens"
    __table_args__ = (
        UniqueConstraint("grupo", "nome_chave", name="uix_categoria_grupo_nome"),
        UniqueConstraint("id", "grupo", name="uix_categoria_id_grupo"),
        CheckConstraint("grupo IN ('medicamento', 'material')", name="ck_categoria_grupo"),
    )

    id = Column(Integer, primary_key=True)
    grupo = Column(String(20), nullable=False)
    nome = Column(String(100), nullable=False)
    nome_chave = Column(String(300), nullable=False)
    ativo = Column(Boolean, nullable=False, server_default=true())


class LocalDestino(Base):
    __tablename__ = "locais_destino"
    __table_args__ = (
        UniqueConstraint("nome_chave", name="uix_local_destino_nome"),
    )

    id = Column(Integer, primary_key=True)
    nome = Column(String(100), nullable=False)
    nome_chave = Column(String(300), nullable=False)
    ativo = Column(Boolean, nullable=False, server_default=true())


class AuditoriaAcesso(Base):
    __tablename__ = "auditoria_acessos"

    id = Column(Integer, primary_key=True)
    administrador_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    funcao_anterior = Column(String(100), nullable=False)
    ativo_anterior = Column(Boolean, nullable=True)
    funcao_nova = Column(String(100), nullable=False)
    ativo_novo = Column(Boolean, nullable=False)
    data_alteracao = Column(DateTime(timezone=True), nullable=False)


class Medicamento(Base):
    __tablename__ = "medicamentos"

    __table_args__ = (
        UniqueConstraint("nome", "dosagem", "unidade_dosagem", name="uix_nome_dosagem_unidade"),
        UniqueConstraint(
            "nome", "unidade_controle", "especificacao",
            name="uix_material_nome_unidade_especificacao"
        ),
        ForeignKeyConstraint(
            ["categoria_id", "grupo"], ["categorias_itens.id", "categorias_itens.grupo"],
            name="fk_item_categoria_grupo"
        ),
        CheckConstraint(
            "(grupo = 'medicamento' AND dosagem IS NOT NULL "
            "AND unidade_dosagem IS NOT NULL AND unidade_controle IS NULL AND especificacao IS NULL) "
            "OR (grupo = 'material' AND dosagem IS NULL AND unidade_dosagem IS NULL "
            "AND unidade_controle IS NOT NULL AND especificacao IS NOT NULL AND categoria_id IS NOT NULL)",
            name="ck_item_campos_grupo"
        ),
        Index("ix_medicamentos_grupo_categoria_id", "grupo", "categoria_id", "id"),
    )
    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    nome = Column(String(100), nullable=False)
    descricao = Column(Text, nullable=True)
    dosagem = Column(Float, nullable=True)
    unidade_dosagem = Column(String(50), nullable=True)
    grupo = Column(String(20), nullable=False, server_default=text("'medicamento'"))
    categoria_id = Column(Integer, nullable=True)
    unidade_controle = Column(String(50), nullable=True)
    especificacao = Column(String(200), nullable=True)


class Lote(Base):
    __tablename__ = "lotes"

    __table_args__ = (
        UniqueConstraint(
            "medicamento_id",
            "numero_lote",
            name="uix_lote_medicamento_numero"
        ),
        UniqueConstraint(
            "id",
            "medicamento_id",
            name="uix_lote_id_medicamento"
        ),
        CheckConstraint(
            "quantidade >= 0",
            name="ck_lotes_quantidade_nao_negativa"
        ),
        CheckConstraint(
            f"quantidade <= {SALDO_MAXIMO}",
            name="ck_lotes_quantidade_limite"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        nullable=False,
        
    )
    medicamento_id = Column(
        Integer,
        ForeignKey("medicamentos.id"),
        nullable=False
    )
    numero_lote = Column(String(100), nullable=False)
    data_validade = Column(DateTime, nullable=True)
    quantidade = Column(Integer, nullable=False, default=0)

    def __init__(
        self,
        medicamento_id,
        numero_lote,
        data_validade,
        quantidade=0
    ):
        self.medicamento_id = medicamento_id
        self.numero_lote = numero_lote
        self.data_validade = data_validade
        self.quantidade = quantidade
   

class Movimentacao(Base):
    __tablename__ = "movimentacoes"

    __table_args__ = (
        ForeignKeyConstraint(
            ["lote_id", "medicamento_id"],
            ["lotes.id", "lotes.medicamento_id"],
            name="fk_movimentacao_lote_medicamento"
        ),
        UniqueConstraint(
            "chave_operacao",
            name="uix_movimentacao_chave_operacao"
        ),
        UniqueConstraint("estorno_de_id", name="uix_movimentacao_estorno"),
        CheckConstraint(
            "estorno_de_id IS NULL OR (estorno_de_id <> id AND local_destino_id IS NULL "
            "AND descricao IS NOT NULL AND length(trim(descricao)) > 0)",
            name="ck_movimentacao_estorno",
        ),
        CheckConstraint(
            "quantidade > 0",
            name="ck_movimentacao_quantidade_positiva"
        ),
        CheckConstraint(
            "tipo_movimentacao IN ('entrada', 'saida')",
            name="ck_movimentacao_tipo"
        ),
        CheckConstraint(
            "tipo_movimentacao = 'saida' OR local_destino_id IS NULL",
            name="ck_movimentacao_destino_saida"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        nullable=False,
       
    )
    medicamento_id = Column(
        Integer,
        ForeignKey("medicamentos.id"),
        nullable=False,
        index=True
    )
    lote_id = Column(Integer, nullable=False, index=True)
    usuario_id = Column(
        Integer,
        ForeignKey("usuarios.id"),
        nullable=False
    )
    chave_operacao = Column(String(36), nullable=False)
    tipo_movimentacao = Column(String(50), nullable=False)
    descricao = Column(Text, nullable=True)
    quantidade = Column(Integer, nullable=False)
    data_movimentacao = Column(DateTime, nullable=False)
    local_destino_id = Column(
        Integer, ForeignKey("locais_destino.id", name="fk_movimentacao_local_destino"), nullable=True
    )
    estorno_de_id = Column(
        Integer, ForeignKey("movimentacoes.id", name="fk_movimentacao_estorno"), nullable=True
    )

    def __init__(
        self,
        medicamento_id,
        lote_id,
        usuario_id,
        chave_operacao,
        tipo_movimentacao,
        quantidade,
        data_movimentacao,
        descricao="",
        local_destino_id=None,
        estorno_de_id=None,
    ):
        self.medicamento_id = medicamento_id
        self.lote_id = lote_id
        self.usuario_id = usuario_id
        self.chave_operacao = chave_operacao
        self.tipo_movimentacao = tipo_movimentacao
        self.quantidade = quantidade
        self.data_movimentacao = data_movimentacao
        self.descricao = descricao
        self.local_destino_id = local_destino_id
        self.estorno_de_id = estorno_de_id
