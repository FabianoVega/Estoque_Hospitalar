"""Adiciona categorias, materiais, destinos e auditoria de acessos."""

from alembic import op
import sqlalchemy as sa


revision = "68af68a200c1"
down_revision = "5fcdedc4e519"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "categorias_itens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("grupo", sa.String(20), nullable=False),
        sa.Column("nome", sa.String(100), nullable=False),
        sa.Column("nome_chave", sa.String(300), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.UniqueConstraint("grupo", "nome_chave", name="uix_categoria_grupo_nome"),
        sa.UniqueConstraint("id", "grupo", name="uix_categoria_id_grupo"),
        sa.CheckConstraint("grupo IN ('medicamento', 'material')", name="ck_categoria_grupo"),
    )
    op.create_table(
        "locais_destino",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(100), nullable=False),
        sa.Column("nome_chave", sa.String(300), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.UniqueConstraint("nome_chave", name="uix_local_destino_nome"),
    )
    op.create_table(
        "auditoria_acessos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("administrador_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("funcao_anterior", sa.String(100), nullable=False),
        sa.Column("ativo_anterior", sa.Boolean(), nullable=True),
        sa.Column("funcao_nova", sa.String(100), nullable=False),
        sa.Column("ativo_novo", sa.Boolean(), nullable=False),
        sa.Column("data_alteracao", sa.DateTime(timezone=True), nullable=False),
    )

    with op.batch_alter_table("medicamentos") as lote:
        lote.add_column(sa.Column(
            "grupo", sa.String(20), nullable=False, server_default=sa.text("'medicamento'")
        ))
        lote.add_column(sa.Column("categoria_id", sa.Integer(), nullable=True))
        lote.add_column(sa.Column("unidade_controle", sa.String(50), nullable=True))
        lote.add_column(sa.Column("especificacao", sa.String(200), nullable=True))
        lote.alter_column("dosagem", existing_type=sa.Float(), nullable=True)
        lote.alter_column("unidade_dosagem", existing_type=sa.String(50), nullable=True)
        lote.create_foreign_key(
            "fk_item_categoria_grupo", "categorias_itens",
            ["categoria_id", "grupo"], ["id", "grupo"]
        )
        lote.create_unique_constraint(
            "uix_material_nome_unidade_especificacao",
            ["nome", "unidade_controle", "especificacao"]
        )
        lote.create_check_constraint(
            "ck_item_campos_grupo",
            "(grupo = 'medicamento' AND dosagem IS NOT NULL "
            "AND unidade_dosagem IS NOT NULL AND unidade_controle IS NULL AND especificacao IS NULL) "
            "OR (grupo = 'material' AND dosagem IS NULL AND unidade_dosagem IS NULL "
            "AND unidade_controle IS NOT NULL AND especificacao IS NOT NULL AND categoria_id IS NOT NULL)"
        )
        lote.create_index("ix_medicamentos_grupo_categoria_id", ["grupo", "categoria_id", "id"])

    with op.batch_alter_table("lotes") as lote:
        lote.alter_column("data_validade", existing_type=sa.DateTime(), nullable=True)
        lote.create_check_constraint("ck_lotes_quantidade_limite", "quantidade <= 2147483647")

    with op.batch_alter_table("movimentacoes") as lote:
        lote.add_column(sa.Column("local_destino_id", sa.Integer(), nullable=True))
        lote.create_foreign_key(
            "fk_movimentacao_local_destino", "locais_destino", ["local_destino_id"], ["id"]
        )
        lote.create_check_constraint(
            "ck_movimentacao_destino_saida",
            "tipo_movimentacao = 'saida' OR local_destino_id IS NULL"
        )


def downgrade():
    if op.get_context().as_sql:
        raise RuntimeError("A reversão precisa verificar se o banco contém dados novos.")

    conexao = op.get_bind()
    tem_dados_novos = conexao.scalar(sa.text("""
        SELECT EXISTS (SELECT 1 FROM categorias_itens)
            OR EXISTS (SELECT 1 FROM locais_destino)
            OR EXISTS (SELECT 1 FROM auditoria_acessos)
            OR EXISTS (SELECT 1 FROM medicamentos WHERE grupo = 'material')
            OR EXISTS (SELECT 1 FROM lotes WHERE data_validade IS NULL)
    """))
    if tem_dados_novos:
        raise RuntimeError(
            "A reversão descartaria dados do catálogo ou da auditoria. "
            "Planeje a recuperação com um backup antes de voltar à versão anterior."
        )

    with op.batch_alter_table("movimentacoes") as lote:
        lote.drop_constraint("ck_movimentacao_destino_saida", type_="check")
        lote.drop_constraint("fk_movimentacao_local_destino", type_="foreignkey")
        lote.drop_column("local_destino_id")

    with op.batch_alter_table("lotes") as lote:
        lote.drop_constraint("ck_lotes_quantidade_limite", type_="check")
        lote.alter_column("data_validade", existing_type=sa.DateTime(), nullable=False)

    with op.batch_alter_table("medicamentos") as lote:
        lote.drop_index("ix_medicamentos_grupo_categoria_id")
        lote.drop_constraint("ck_item_campos_grupo", type_="check")
        lote.drop_constraint("uix_material_nome_unidade_especificacao", type_="unique")
        lote.drop_constraint("fk_item_categoria_grupo", type_="foreignkey")
        lote.alter_column("unidade_dosagem", existing_type=sa.String(50), nullable=False)
        lote.alter_column("dosagem", existing_type=sa.Float(), nullable=False)
        lote.drop_column("especificacao")
        lote.drop_column("unidade_controle")
        lote.drop_column("categoria_id")
        lote.drop_column("grupo")

    op.drop_table("auditoria_acessos")
    op.drop_table("locais_destino")
    op.drop_table("categorias_itens")
