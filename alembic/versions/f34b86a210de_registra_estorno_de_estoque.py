"""Vincula cada estorno à movimentação original."""

from alembic import op
import sqlalchemy as sa


revision = "f34b86a210de"
down_revision = "d149e0ac6f3a"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("movimentacoes") as lote:
        lote.add_column(sa.Column("estorno_de_id", sa.Integer(), nullable=True))
        lote.create_foreign_key(
            "fk_movimentacao_estorno", "movimentacoes", ["estorno_de_id"], ["id"]
        )
        lote.create_unique_constraint("uix_movimentacao_estorno", ["estorno_de_id"])
        lote.create_check_constraint(
            "ck_movimentacao_estorno",
            "estorno_de_id IS NULL OR (estorno_de_id <> id AND local_destino_id IS NULL "
            "AND descricao IS NOT NULL AND length(trim(descricao)) > 0)",
        )


def downgrade():
    if op.get_context().as_sql:
        raise RuntimeError("A reversão precisa verificar os estornos gravados.")
    if op.get_bind().scalar(sa.text("SELECT 1 FROM movimentacoes WHERE estorno_de_id IS NOT NULL LIMIT 1")):
        raise RuntimeError("A reversão descartaria dados de auditoria dos estornos.")
    with op.batch_alter_table("movimentacoes") as lote:
        lote.drop_constraint("ck_movimentacao_estorno", type_="check")
        lote.drop_constraint("uix_movimentacao_estorno", type_="unique")
        lote.drop_constraint("fk_movimentacao_estorno", type_="foreignkey")
        lote.drop_column("estorno_de_id")
