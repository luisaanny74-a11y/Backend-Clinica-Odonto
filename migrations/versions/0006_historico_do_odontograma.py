"""histórico do odontograma: mudança de condições aprovadas e eventos

- `odontograma_registros`: `tipo` (MARCA/REMOCAO), `substitui_id` (marca aprovada alterada/removida), `motivo`
- `odontograma_eventos`: criação, edição e exclusão de marcas (nunca apagado)

Registros existentes ficam como MARCA, sem mudança.

Revision ID: 0006
Revises: 0005
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("odontograma_registros", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("tipo", sa.Enum("MARCA", "REMOCAO", name="tiporegistroodontograma"),
                      nullable=False, server_default="MARCA")
        )
        batch_op.add_column(sa.Column("substitui_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("motivo", sa.Text(), nullable=True))
        batch_op.create_index(batch_op.f("ix_odontograma_registros_substitui_id"), ["substitui_id"], unique=False)
        batch_op.create_foreign_key("fk_odontograma_registros_substitui", "odontograma_registros",
                                    ["substitui_id"], ["id"])

    op.create_table(
        "odontograma_eventos",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("odontograma_id", sa.Integer(), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=False),
        sa.Column("atendimento_id", sa.Integer(), nullable=False),
        sa.Column("acao", sa.Enum("CRIADA", "EDITADA", "EXCLUIDA", name="acaoeventoodontograma"), nullable=False),
        sa.Column("antes", sa.JSON(), nullable=True),
        sa.Column("depois", sa.JSON(), nullable=True),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("criado_em", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["odontograma_id"], ["odontogramas.id"]),
        sa.ForeignKeyConstraint(["atendimento_id"], ["atendimentos.id"]),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("odontograma_eventos", schema=None) as batch_op:
        batch_op.create_index("ix_odontograma_eventos_odontograma", ["odontograma_id", "id"], unique=False)


def downgrade():
    op.drop_table("odontograma_eventos")
    with op.batch_alter_table("odontograma_registros", schema=None) as batch_op:
        batch_op.drop_constraint("fk_odontograma_registros_substitui", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_odontograma_registros_substitui_id"))
        batch_op.drop_column("motivo")
        batch_op.drop_column("substitui_id")
        batch_op.drop_column("tipo")
