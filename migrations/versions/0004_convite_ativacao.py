"""convites de ativação de conta (onboarding pela Coordenação)

Adiciona `convites_ativacao`: link de uso único enviado por e-mail para o
Aluno/Professor definir a própria senha e ativar a conta.

Revision ID: 0004
Revises: 0003
"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "convites_ativacao",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expira_em", sa.DateTime(), nullable=False),
        sa.Column("usado_em", sa.DateTime(), nullable=True),
        sa.Column("criado_em", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    with op.batch_alter_table("convites_ativacao", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_convites_ativacao_usuario_id"), ["usuario_id"], unique=False)


def downgrade():
    # remover a tabela já remove os índices (no MySQL o índice da FK não pode ser apagado antes)
    op.drop_table("convites_ativacao")
