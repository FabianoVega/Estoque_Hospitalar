"""vincula movimentacoes aos lotes

Revision ID: 5fcdedc4e519
Revises: 072316d6df62
Create Date: 2026-10-21 09:47:55.915918

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5fcdedc4e519'
down_revision: Union[str, Sequence[str], None] = '072316d6df62'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _exigir_historico_vazio():
    existe = op.get_bind().execute(
        sa.text("SELECT 1 FROM movimentacoes LIMIT 1")
    ).first()

    if existe is not None:
        raise RuntimeError(
            "Migração interrompida: existem movimentações. "
            "É necessário um plano de preservação do histórico."
        )


def upgrade():
    _exigir_historico_vazio()

    with op.batch_alter_table("lotes") as batch_op:
        batch_op.create_unique_constraint(
            "uix_lote_id_medicamento",
            ["id", "medicamento_id"]
        )

    with op.batch_alter_table("movimentacoes") as batch_op:
        batch_op.add_column(
            sa.Column("lote_id", sa.Integer(), nullable=False)
        )
        batch_op.add_column(
            sa.Column("chave_operacao", sa.String(36), nullable=False)
        )
        batch_op.create_foreign_key(
            "fk_movimentacao_lote_medicamento",
            "lotes",
            ["lote_id", "medicamento_id"],
            ["id", "medicamento_id"]
        )
        batch_op.create_unique_constraint(
            "uix_movimentacao_chave_operacao",
            ["chave_operacao"]
        )
        batch_op.create_check_constraint(
            "ck_movimentacao_quantidade_positiva",
            "quantidade > 0"
        )
        batch_op.create_check_constraint(
            "ck_movimentacao_tipo",
            "tipo_movimentacao IN ('entrada', 'saida')"
        )
        batch_op.create_index(
            "ix_movimentacoes_medicamento_id",
            ["medicamento_id"]
        )
        batch_op.create_index(
            "ix_movimentacoes_lote_id",
            ["lote_id"]
        )


def downgrade():
    _exigir_historico_vazio()

    with op.batch_alter_table("movimentacoes") as batch_op:
        batch_op.drop_index("ix_movimentacoes_lote_id")
        batch_op.drop_index("ix_movimentacoes_medicamento_id")

        batch_op.drop_constraint(
            "fk_movimentacao_lote_medicamento",
            type_="foreignkey"
        )
        batch_op.drop_constraint(
            "uix_movimentacao_chave_operacao",
            type_="unique"
        )
        batch_op.drop_constraint(
            "ck_movimentacao_tipo",
            type_="check"
        )
        batch_op.drop_constraint(
            "ck_movimentacao_quantidade_positiva",
            type_="check"
        )
        batch_op.drop_column("chave_operacao")
        batch_op.drop_column("lote_id")

    with op.batch_alter_table("lotes") as batch_op:
        batch_op.drop_constraint(
            "uix_lote_id_medicamento",
            type_="unique"
        )
