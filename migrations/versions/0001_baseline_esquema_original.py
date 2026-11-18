"""baseline: esquema original (17 tabelas)

Revision ID: 0001
Revises: 
Create Date: 2026-11-12 10:32:09.770689

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Esquema original do projeto. Bancos que já têm estas tabelas: `flask db stamp 0001`.
    op.create_table('condicoes_medicas',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('nome', sa.String(length=100), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('nome')
    )
    op.create_table('condicoes_odontologicas',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('codigo', sa.String(length=50), nullable=False),
    sa.Column('nome', sa.String(length=150), nullable=False),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('codigo')
    )
    op.create_table('especialidades',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('nome', sa.String(length=100), nullable=False),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('nome')
    )
    op.create_table('pacientes',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('nome_completo', sa.String(length=150), nullable=False),
    sa.Column('cpf', sa.String(length=11), nullable=True),
    sa.Column('rg', sa.String(length=30), nullable=True),
    sa.Column('data_nascimento', sa.Date(), nullable=True),
    sa.Column('sexo', sa.String(length=30), nullable=True),
    sa.Column('estado_civil', sa.String(length=30), nullable=True),
    sa.Column('etnia', sa.String(length=50), nullable=True),
    sa.Column('naturalidade', sa.String(length=100), nullable=True),
    sa.Column('endereco', sa.String(length=255), nullable=True),
    sa.Column('cep', sa.String(length=8), nullable=True),
    sa.Column('uf', sa.String(length=2), nullable=True),
    sa.Column('telefone', sa.String(length=20), nullable=True),
    sa.Column('celular', sa.String(length=20), nullable=True),
    sa.Column('profissao', sa.String(length=100), nullable=True),
    sa.Column('escolaridade', sa.String(length=100), nullable=True),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.Column('atualizado_em', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('pacientes', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pacientes_cpf'), ['cpf'], unique=True)

    op.create_table('usuarios',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('nome', sa.String(length=150), nullable=False),
    sa.Column('email', sa.String(length=150), nullable=False),
    sa.Column('senha_hash', sa.String(length=255), nullable=False),
    sa.Column('matricula', sa.String(length=30), nullable=True),
    sa.Column('perfil', sa.Enum('ALUNO', 'PROFESSOR', 'ADMIN', 'RECEPCAO', name='perfilusuario'), nullable=False),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.Column('atualizado_em', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('matricula')
    )
    with op.batch_alter_table('usuarios', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_usuarios_email'), ['email'], unique=True)

    op.create_table('alergias',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('paciente_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.Enum('MEDICAMENTO', 'ANESTESICO', 'ALIMENTO', 'MATERIAL', 'OUTRA', name='tipoalergia'), nullable=False),
    sa.Column('agente', sa.String(length=150), nullable=False),
    sa.Column('reacao', sa.Text(), nullable=True),
    sa.Column('ativa', sa.Boolean(), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['paciente_id'], ['pacientes.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('medicamentos_paciente',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('paciente_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=150), nullable=False),
    sa.Column('dosagem', sa.String(length=100), nullable=True),
    sa.Column('frequencia', sa.String(length=100), nullable=True),
    sa.Column('observacao', sa.Text(), nullable=True),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['paciente_id'], ['pacientes.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('paciente_condicoes_medicas',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('paciente_id', sa.Integer(), nullable=False),
    sa.Column('condicao_id', sa.Integer(), nullable=False),
    sa.Column('ativo', sa.Boolean(), nullable=False),
    sa.Column('observacao', sa.Text(), nullable=True),
    sa.Column('registrado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['condicao_id'], ['condicoes_medicas.id'], ),
    sa.ForeignKeyConstraint(['paciente_id'], ['pacientes.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('prontuarios',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('paciente_id', sa.Integer(), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['paciente_id'], ['pacientes.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('paciente_id')
    )
    op.create_table('atendimentos',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('prontuario_id', sa.Integer(), nullable=False),
    sa.Column('especialidade_id', sa.Integer(), nullable=False),
    sa.Column('aluno_id', sa.Integer(), nullable=False),
    sa.Column('iniciado_em', sa.DateTime(), nullable=False),
    sa.Column('finalizado_em', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['aluno_id'], ['usuarios.id'], ),
    sa.ForeignKeyConstraint(['especialidade_id'], ['especialidades.id'], ),
    sa.ForeignKeyConstraint(['prontuario_id'], ['prontuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('odontogramas',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('prontuario_id', sa.Integer(), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['prontuario_id'], ['prontuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('fichas',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('atendimento_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=50), nullable=False),
    sa.Column('status', sa.Enum('RASCUNHO', 'AGUARDANDO_APROVACAO', 'CORRECAO_SOLICITADA', 'APROVADA', name='statusficha'), nullable=False),
    sa.Column('versao', sa.Integer(), nullable=False),
    sa.Column('criada_em', sa.DateTime(), nullable=False),
    sa.Column('enviada_em', sa.DateTime(), nullable=True),
    sa.Column('aprovada_em', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['atendimento_id'], ['atendimentos.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('odontograma_registros',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('odontograma_id', sa.Integer(), nullable=False),
    sa.Column('atendimento_id', sa.Integer(), nullable=False),
    sa.Column('numero_dente', sa.Integer(), nullable=False),
    sa.Column('face', sa.Enum('VESTIBULAR', 'LINGUAL', 'PALATINA', 'MESIAL', 'DISTAL', 'OCLUSAL', 'INCISAL', 'DENTE_INTEIRO', name='facedente'), nullable=False),
    sa.Column('condicao_id', sa.Integer(), nullable=False),
    sa.Column('observacao', sa.Text(), nullable=True),
    sa.Column('registrado_por', sa.Integer(), nullable=False),
    sa.Column('registrado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['atendimento_id'], ['atendimentos.id'], ),
    sa.ForeignKeyConstraint(['condicao_id'], ['condicoes_odontologicas.id'], ),
    sa.ForeignKeyConstraint(['odontograma_id'], ['odontogramas.id'], ),
    sa.ForeignKeyConstraint(['registrado_por'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('sinais_vitais',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('atendimento_id', sa.Integer(), nullable=False),
    sa.Column('pressao_sistolica', sa.Integer(), nullable=True),
    sa.Column('pressao_diastolica', sa.Integer(), nullable=True),
    sa.Column('pulso', sa.Integer(), nullable=True),
    sa.Column('frequencia_respiratoria', sa.Integer(), nullable=True),
    sa.Column('temperatura', sa.Numeric(precision=4, scale=1), nullable=True),
    sa.Column('peso', sa.Numeric(precision=5, scale=2), nullable=True),
    sa.Column('altura', sa.Numeric(precision=4, scale=2), nullable=True),
    sa.Column('glicemia', sa.Numeric(precision=6, scale=2), nullable=True),
    sa.Column('registrado_por', sa.Integer(), nullable=False),
    sa.Column('registrado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['atendimento_id'], ['atendimentos.id'], ),
    sa.ForeignKeyConstraint(['registrado_por'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('aprovacoes',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('ficha_id', sa.Integer(), nullable=False),
    sa.Column('professor_id', sa.Integer(), nullable=False),
    sa.Column('decisao', sa.Enum('APROVADA', 'CORRECAO_SOLICITADA', name='decisaoaprovacao'), nullable=False),
    sa.Column('observacao', sa.Text(), nullable=True),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['ficha_id'], ['fichas.id'], ),
    sa.ForeignKeyConstraint(['professor_id'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('fichas_semiologia',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('ficha_id', sa.Integer(), nullable=False),
    sa.Column('queixa_principal', sa.Text(), nullable=True),
    sa.Column('historia_doenca_atual', sa.Text(), nullable=True),
    sa.Column('antecedentes_familiares', sa.Text(), nullable=True),
    sa.Column('observacoes_gerais', sa.Text(), nullable=True),
    sa.Column('diagnostico', sa.Text(), nullable=True),
    sa.Column('plano_tratamento', sa.Text(), nullable=True),
    sa.Column('necessita_encaminhamento', sa.Boolean(), nullable=True),
    sa.Column('especialidade_encaminhamento_id', sa.Integer(), nullable=True),
    sa.Column('motivo_encaminhamento', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['especialidade_encaminhamento_id'], ['especialidades.id'], ),
    sa.ForeignKeyConstraint(['ficha_id'], ['fichas.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('ficha_id')
    )
    op.create_table('historico_status_ficha',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('ficha_id', sa.Integer(), nullable=False),
    sa.Column('status_anterior', sa.String(length=50), nullable=True),
    sa.Column('status_novo', sa.String(length=50), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['ficha_id'], ['fichas.id'], ),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    # Esquema original do projeto. Bancos que já têm estas tabelas: `flask db stamp 0001`.
    op.drop_table('historico_status_ficha')
    op.drop_table('fichas_semiologia')
    op.drop_table('aprovacoes')
    op.drop_table('sinais_vitais')
    op.drop_table('odontograma_registros')
    op.drop_table('fichas')
    op.drop_table('odontogramas')
    op.drop_table('atendimentos')
    op.drop_table('prontuarios')
    op.drop_table('paciente_condicoes_medicas')
    op.drop_table('medicamentos_paciente')
    op.drop_table('alergias')
    with op.batch_alter_table('usuarios', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_usuarios_email'))

    op.drop_table('usuarios')
    with op.batch_alter_table('pacientes', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pacientes_cpf'))

    op.drop_table('pacientes')
    op.drop_table('especialidades')
    op.drop_table('condicoes_odontologicas')
    op.drop_table('condicoes_medicas')
