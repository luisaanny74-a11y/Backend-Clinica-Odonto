"""adiciona medicamentos, alergias e hábitos à ficha de semiologia

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "fichas_semiologia",
        sa.Column("medicamentos_alergias", sa.Text(), nullable=True),
    )
    op.add_column(
        "fichas_semiologia",
        sa.Column("habitos_historia_odontologica", sa.Text(), nullable=True),
    )


def downgrade():
    op.drop_column("fichas_semiologia", "habitos_historia_odontologica")
    op.drop_column("fichas_semiologia", "medicamentos_alergias")
