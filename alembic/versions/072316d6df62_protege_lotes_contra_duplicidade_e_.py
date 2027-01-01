"""protege lotes contra duplicidade e saldo negativo

Revision ID: 072316d6df62
Revises: 76f21608d5df
Create Date: 2026-10-14 23:33:26.013597

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '072316d6df62'
down_revision: Union[str, Sequence[str], None] = '76f21608d5df'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    with op.batch_alter_table("lotes") as batch_op:
        batch_op.create_unique_constraint(
            "uix_lote_medicamento_numero",
            ["medicamento_id", "numero_lote"]
        )
        batch_op.create_check_constraint(
            "ck_lotes_quantidade_nao_negativa",
            "quantidade >= 0"
        )


def downgrade():
    with op.batch_alter_table("lotes") as batch_op:
        batch_op.drop_constraint(
            "ck_lotes_quantidade_nao_negativa",
            type_="check"
        )
        batch_op.drop_constraint(
            "uix_lote_medicamento_numero",
            type_="unique"
        )