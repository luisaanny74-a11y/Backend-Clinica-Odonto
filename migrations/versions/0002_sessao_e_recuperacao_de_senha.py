"""sessão (logout) e recuperação de senha

Adiciona `tokens_revogados` (lista de revogação de JWT) e `recuperacoes_senha`
(códigos de uso único enviados por e-mail).

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('recuperacoes_senha',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('codigo_hash', sa.String(length=64), nullable=False),
    sa.Column('expira_em', sa.DateTime(), nullable=False),
    sa.Column('tentativas', sa.Integer(), nullable=False),
    sa.Column('usado_em', sa.DateTime(), nullable=True),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('recuperacoes_senha', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_recuperacoes_senha_usuario_id'), ['usuario_id'], unique=False)

    op.create_table('tokens_revogados',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('jti', sa.String(length=64), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('expira_em', sa.DateTime(), nullable=False),
    sa.Column('revogado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('jti')
    )
    with op.batch_alter_table('tokens_revogados', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_tokens_revogados_expira_em'), ['expira_em'], unique=False)


def downgrade():
    op.drop_table('tokens_revogados')
    op.drop_table('recuperacoes_senha')
