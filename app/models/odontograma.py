from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.extensions import db
from app.models.enums import FaceDente
from app.utils.time import utcnow


class Odontograma(db.Model):
    __tablename__ = "odontogramas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    prontuario_id = Column(Integer, ForeignKey("prontuarios.id"), nullable=False)
    criado_em = Column(DateTime, nullable=False, default=utcnow)

    prontuario = relationship("Prontuario", back_populates="odontogramas")
    registros = relationship(
        "OdontogramaRegistro", back_populates="odontograma", order_by="OdontogramaRegistro.id"
    )


class CondicaoOdontologica(db.Model):
    """Catálogo de condições por dente/face (cárie, restauração, ausente...)."""

    __tablename__ = "condicoes_odontologicas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    codigo = Column(String(50), nullable=False, unique=True)
    nome = Column(String(150), nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)


class OdontogramaRegistro(db.Model):
    __tablename__ = "odontograma_registros"

    id = Column(Integer, primary_key=True, autoincrement=True)
    odontograma_id = Column(Integer, ForeignKey("odontogramas.id"), nullable=False)
    atendimento_id = Column(Integer, ForeignKey("atendimentos.id"), nullable=False)
    numero_dente = Column(Integer, nullable=False)
    face = Column(Enum(FaceDente), nullable=False)
    condicao_id = Column(Integer, ForeignKey("condicoes_odontologicas.id"), nullable=False)
    observacao = Column(Text, nullable=True)
    registrado_por = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    registrado_em = Column(DateTime, nullable=False, default=utcnow)

    odontograma = relationship("Odontograma", back_populates="registros")
    condicao = relationship("CondicaoOdontologica")
