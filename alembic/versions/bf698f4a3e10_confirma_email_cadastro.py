"""Guarda os códigos de confirmação e a data de verificação do cadastro."""

from alembic import op
import sqlalchemy as sa


revision = "bf698f4a3e10"
down_revision = "68af68a200c1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("usuarios", sa.Column("email_confirmado_em", sa.DateTime(), nullable=True))
    op.create_table(
        "confirmacoes_cadastro",
        sa.Column("email", sa.String(100), primary_key=True),
        sa.Column("desafio", sa.String(32), nullable=False),
        sa.Column("codigo_mac", sa.String(64), nullable=True),
        sa.Column("comprovante_mac", sa.String(64), nullable=True),
        sa.Column("criado_na_janela_em", sa.DateTime(), nullable=False),
        sa.Column("reenviar_apos", sa.DateTime(), nullable=False),
        sa.Column("expira_em", sa.DateTime(), nullable=False),
        sa.Column("confirmado_em", sa.DateTime(), nullable=True),
        sa.Column("tentativas", sa.Integer(), nullable=False),
        sa.Column("envios", sa.Integer(), nullable=False),
        sa.CheckConstraint("tentativas BETWEEN 0 AND 5", name="ck_cadastro_tentativas"),
        sa.CheckConstraint("envios BETWEEN 1 AND 3", name="ck_cadastro_envios"),
    )
    op.create_index("ix_confirmacoes_cadastro_expira_em", "confirmacoes_cadastro", ["expira_em"])


def downgrade():
    bind = op.get_bind()
    if op.get_context().as_sql:
        raise RuntimeError("A reversão precisa verificar as confirmações gravadas no banco.")
    if bind.scalar(sa.text("SELECT 1 FROM usuarios WHERE email_confirmado_em IS NOT NULL LIMIT 1")):
        raise RuntimeError("A reversão descartaria registros de confirmação de e-mail.")
    if bind.scalar(sa.text("SELECT 1 FROM confirmacoes_cadastro LIMIT 1")):
        raise RuntimeError("A reversão descartaria verificações de cadastro em andamento.")
    op.drop_index("ix_confirmacoes_cadastro_expira_em", table_name="confirmacoes_cadastro")
    op.drop_table("confirmacoes_cadastro")
    op.drop_column("usuarios", "email_confirmado_em")
