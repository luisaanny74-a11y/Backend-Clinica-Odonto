"""documentos e exames anexados ao prontuário

Adiciona `documentos_prontuario`: PDF, imagem ou Word guardados na própria tabela
(MEDIUMBLOB no MySQL/TiDB), com remoção lógica.

Revision ID: 0005
Revises: 0004
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "documentos_prontuario",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("prontuario_id", sa.Integer(), nullable=False),
        sa.Column("atendimento_id", sa.Integer(), nullable=True),
        sa.Column("tipo", sa.Enum("EXAME", "DOCUMENTO", "TERMO_CONSENTIMENTO", name="tipodocumento"), nullable=False),
        sa.Column("titulo", sa.String(length=150), nullable=False),
        sa.Column("nome_arquivo", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("tamanho", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("conteudo", sa.LargeBinary().with_variant(mysql.MEDIUMBLOB(), "mysql"), nullable=False),
        sa.Column("data_documento", sa.Date(), nullable=True),
        sa.Column("assinado_por", sa.String(length=150), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("enviado_por_id", sa.Integer(), nullable=False),
        sa.Column("enviado_em", sa.DateTime(), nullable=False),
        sa.Column("removido_em", sa.DateTime(), nullable=True),
        sa.Column("removido_por_id", sa.Integer(), nullable=True),
        sa.Column("motivo_remocao", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["prontuario_id"], ["prontuarios.id"]),
        sa.ForeignKeyConstraint(["atendimento_id"], ["atendimentos.id"]),
        sa.ForeignKeyConstraint(["enviado_por_id"], ["usuarios.id"]),
        sa.ForeignKeyConstraint(["removido_por_id"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("documentos_prontuario", schema=None) as batch_op:
        batch_op.create_index(
            "ix_documentos_prontuario_prontuario_atendimento", ["prontuario_id", "atendimento_id"], unique=False
        )


def downgrade():
    op.drop_table("documentos_prontuario")
