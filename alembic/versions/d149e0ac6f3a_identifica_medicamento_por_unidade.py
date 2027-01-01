"""Inclui a unidade na identificação da dosagem de um medicamento."""

from alembic import op
import sqlalchemy as sa


revision = "d149e0ac6f3a"
down_revision = "bf698f4a3e10"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("medicamentos") as lote:
        lote.drop_constraint("uix_nome_dosagem", type_="unique")
        lote.create_unique_constraint(
            "uix_nome_dosagem_unidade", ["nome", "dosagem", "unidade_dosagem"]
        )


def downgrade():
    if op.get_context().as_sql:
        raise RuntimeError("A reversão precisa verificar as apresentações já cadastradas.")
    if op.get_bind().scalar(sa.text("""
        SELECT 1 FROM medicamentos
        WHERE dosagem IS NOT NULL
        GROUP BY nome, dosagem
        HAVING count(*) > 1
        LIMIT 1
    """)):
        raise RuntimeError("A reversão entraria em conflito com apresentações de unidades diferentes.")
    with op.batch_alter_table("medicamentos") as lote:
        lote.drop_constraint("uix_nome_dosagem_unidade", type_="unique")
        lote.create_unique_constraint("uix_nome_dosagem", ["nome", "dosagem"])
