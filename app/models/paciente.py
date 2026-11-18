from sqlalchemy import Boolean, Column, Date, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.extensions import db
from app.models.enums import TipoAlergia
from app.utils.time import utcnow


class Paciente(db.Model):
    __tablename__ = "pacientes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome_completo = Column(String(150), nullable=False)
    cpf = Column(String(11), unique=True, nullable=True, index=True)
    rg = Column(String(30), nullable=True)
    data_nascimento = Column(Date, nullable=True)
    sexo = Column(String(30), nullable=True)
    estado_civil = Column(String(30), nullable=True)
    etnia = Column(String(50), nullable=True)
    naturalidade = Column(String(100), nullable=True)
    endereco = Column(String(255), nullable=True)
    cep = Column(String(8), nullable=True)
    uf = Column(String(2), nullable=True)
    telefone = Column(String(20), nullable=True)
    celular = Column(String(20), nullable=True)
    profissao = Column(String(100), nullable=True)
    escolaridade = Column(String(100), nullable=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)
    atualizado_em = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    # Prontuário (1:1) e informações clínicas compartilhadas acompanham o paciente.
    prontuario = relationship(
        "Prontuario", back_populates="paciente", uselist=False, cascade="all, delete-orphan"
    )
    alergias = relationship("Alergia", back_populates="paciente", cascade="all, delete-orphan")
    medicamentos = relationship(
        "MedicamentoPaciente", back_populates="paciente", cascade="all, delete-orphan"
    )
    condicoes_medicas = relationship(
        "PacienteCondicaoMedica", back_populates="paciente", cascade="all, delete-orphan"
    )

    @property
    def prontuario_id(self):
        return self.prontuario.id if self.prontuario is not None else None


class Prontuario(db.Model):
    __tablename__ = "prontuarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"), nullable=False, unique=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)

    paciente = relationship("Paciente", back_populates="prontuario")
    atendimentos = relationship("Atendimento", back_populates="prontuario")
    odontogramas = relationship("Odontograma", back_populates="prontuario")

    # A visão clínica do prontuário agrega os dados compartilhados do paciente.
    @property
    def condicoes_medicas(self):
        return self.paciente.condicoes_medicas

    @property
    def alergias(self):
        return self.paciente.alergias

    @property
    def medicamentos(self):
        return self.paciente.medicamentos


class CondicaoMedica(db.Model):
    """Catálogo de condições médicas (diabetes, hipertensão...)."""

    __tablename__ = "condicoes_medicas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(100), nullable=False, unique=True)


class PacienteCondicaoMedica(db.Model):
    __tablename__ = "paciente_condicoes_medicas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"), nullable=False)
    condicao_id = Column(Integer, ForeignKey("condicoes_medicas.id"), nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)
    observacao = Column(Text, nullable=True)
    registrado_em = Column(DateTime, nullable=False, default=utcnow)

    paciente = relationship("Paciente", back_populates="condicoes_medicas")
    condicao = relationship("CondicaoMedica")


class Alergia(db.Model):
    __tablename__ = "alergias"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"), nullable=False)
    tipo = Column(Enum(TipoAlergia), nullable=False)
    agente = Column(String(150), nullable=False)
    reacao = Column(Text, nullable=True)
    ativa = Column(Boolean, nullable=False, default=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)

    paciente = relationship("Paciente", back_populates="alergias")


class MedicamentoPaciente(db.Model):
    __tablename__ = "medicamentos_paciente"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"), nullable=False)
    nome = Column(String(150), nullable=False)
    dosagem = Column(String(100), nullable=True)
    frequencia = Column(String(100), nullable=True)
    observacao = Column(Text, nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)

    paciente = relationship("Paciente", back_populates="medicamentos")
