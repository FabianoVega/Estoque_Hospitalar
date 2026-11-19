from sqlalchemy import UniqueConstraint, create_engine, Column, Integer, String, DateTime, ForeignKey, Float, Boolean, Text, event
from sqlalchemy.orm import declarative_base
from sqlalchemy import CheckConstraint, ForeignKeyConstraint
from database.configuracao import DATABASE_URL

# conexão do banco
db = create_engine(DATABASE_URL)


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

    def __init__(self, nome, email, senha, admin=False, funcao="", ativo=True):
        self.nome = nome
        self.email = email
        self.senha = senha
        self.admin = admin
        self.funcao = funcao
        self.ativo = ativo 

class Medicamento(Base):
    __tablename__ = "medicamentos"

    __table_args__ = (
        UniqueConstraint('nome', 'dosagem', name='uix_nome_dosagem'),
    )
    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    nome = Column(String(100), nullable=False)
    descricao = Column(Text, nullable=True)
    dosagem = Column(Float, nullable=False)
    unidade_dosagem = Column(String(50), nullable=False) #mg, ml, g, etc.

    def __init__(self, nome, descricao="", dosagem=0.0, unidade_dosagem=""):
        self.nome = nome
        self.descricao = descricao
        self.dosagem = dosagem
        self.unidade_dosagem = unidade_dosagem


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
    data_validade = Column(DateTime, nullable=False)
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
        CheckConstraint(
            "quantidade > 0",
            name="ck_movimentacao_quantidade_positiva"
        ),
        CheckConstraint(
            "tipo_movimentacao IN ('entrada', 'saida')",
            name="ck_movimentacao_tipo"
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

    def __init__(
        self,
        medicamento_id,
        lote_id,
        usuario_id,
        chave_operacao,
        tipo_movimentacao,
        quantidade,
        data_movimentacao,
        descricao=""
    ):
        self.medicamento_id = medicamento_id
        self.lote_id = lote_id
        self.usuario_id = usuario_id
        self.chave_operacao = chave_operacao
        self.tipo_movimentacao = tipo_movimentacao
        self.quantidade = quantidade
        self.data_movimentacao = data_movimentacao
        self.descricao = descricao
