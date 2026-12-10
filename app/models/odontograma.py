from sqlalchemy import JSON, Boolean, Column, DateTime, Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.extensions import db
from app.models.enums import AcaoEventoOdontograma, FaceDente, TipoRegistroOdontograma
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
    # MARCA (padrão) ou REMOCAO de uma condição já aprovada; `substitui_id` aponta para a marca
    # aprovada que este registro altera ou remove (a aprovada nunca é mexida diretamente).
    tipo = Column(Enum(TipoRegistroOdontograma), nullable=False, default=TipoRegistroOdontograma.MARCA,
                  server_default=TipoRegistroOdontograma.MARCA.value)
    substitui_id = Column(Integer, ForeignKey("odontograma_registros.id"), nullable=True, index=True)
    motivo = Column(Text, nullable=True)

    odontograma = relationship("Odontograma", back_populates="registros")
    condicao = relationship("CondicaoOdontologica")


class OdontogramaEvento(db.Model):
    """Histórico: toda criação, edição e exclusão de marca. Nunca é apagado.

    `antes`/`depois` são cópias da marca naquele momento; `registro_id` não tem FK
    porque a marca pode ter sido excluída.
    """

    __tablename__ = "odontograma_eventos"
    __table_args__ = (Index("ix_odontograma_eventos_odontograma", "odontograma_id", "id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    odontograma_id = Column(Integer, ForeignKey("odontogramas.id"), nullable=False)
    registro_id = Column(Integer, nullable=False)
    atendimento_id = Column(Integer, ForeignKey("atendimentos.id"), nullable=False)
    acao = Column(Enum(AcaoEventoOdontograma), nullable=False)
    antes = Column(JSON, nullable=True)
    depois = Column(JSON, nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    criado_em = Column(DateTime, nullable=False, default=utcnow)

    usuario = relationship("Usuario")

    @property
    def usuario_nome(self) -> str | None:
        return self.usuario.nome if self.usuario is not None else None
