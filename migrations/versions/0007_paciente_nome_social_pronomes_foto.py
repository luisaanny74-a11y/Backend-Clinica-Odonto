"""paciente: nome social, pronomes e foto de perfil

- `pacientes`: `nome_social`, `pronomes`, `pronomes_outro` (todos opcionais)
- `paciente_fotos`: uma foto por paciente (MEDIUMBLOB no MySQL/TiDB)

Revision ID: 0007
Revises: 0006
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("pacientes", schema=None) as batch_op:
        batch_op.add_column(sa.Column("nome_social", sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column("pronomes", sa.String(length=30), nullable=True))
        batch_op.add_column(sa.Column("pronomes_outro", sa.String(length=60), nullable=True))

    op.create_table(
        "paciente_fotos",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("paciente_id", sa.Integer(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("tamanho", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("conteudo", sa.LargeBinary().with_variant(mysql.MEDIUMBLOB(), "mysql"), nullable=False),
        sa.Column("enviado_por_id", sa.Integer(), nullable=False),
        sa.Column("atualizada_em", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["paciente_id"], ["pacientes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["enviado_por_id"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("paciente_id"),
    )


def downgrade():
    op.drop_table("paciente_fotos")
    with op.batch_alter_table("pacientes", schema=None) as batch_op:
        batch_op.drop_column("pronomes_outro")
        batch_op.drop_column("pronomes")
        batch_op.drop_column("nome_social")
