from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.extensions import db
from app.utils.time import utcnow


class Especialidade(db.Model):
    __tablename__ = "especialidades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(100), nullable=False, unique=True)
    ativo = Column(Boolean, nullable=False, default=True)


class Atendimento(db.Model):
    __tablename__ = "atendimentos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    prontuario_id = Column(Integer, ForeignKey("prontuarios.id"), nullable=False)
    especialidade_id = Column(Integer, ForeignKey("especialidades.id"), nullable=False)
    aluno_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    iniciado_em = Column(DateTime, nullable=False, default=utcnow)
    finalizado_em = Column(DateTime, nullable=True)

    prontuario = relationship("Prontuario", back_populates="atendimentos")
    aluno = relationship("Usuario")
    especialidade = relationship("Especialidade")
    fichas = relationship("Ficha", back_populates="atendimento")
    sinais_vitais = relationship(
        "SinaisVitais", back_populates="atendimento", cascade="all, delete-orphan"
    )

    @property
    def finalizado(self) -> bool:
        return self.finalizado_em is not None


class SinaisVitais(db.Model):
    __tablename__ = "sinais_vitais"

    id = Column(Integer, primary_key=True, autoincrement=True)
    atendimento_id = Column(Integer, ForeignKey("atendimentos.id"), nullable=False)
    pressao_sistolica = Column(Integer, nullable=True)
    pressao_diastolica = Column(Integer, nullable=True)
    pulso = Column(Integer, nullable=True)
    frequencia_respiratoria = Column(Integer, nullable=True)
    temperatura = Column(Numeric(4, 1), nullable=True)
    peso = Column(Numeric(5, 2), nullable=True)
    altura = Column(Numeric(4, 2), nullable=True)
    glicemia = Column(Numeric(6, 2), nullable=True)
    registrado_por = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    registrado_em = Column(DateTime, nullable=False, default=utcnow)

    atendimento = relationship("Atendimento", back_populates="sinais_vitais")
