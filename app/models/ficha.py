from __future__ import annotations

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.extensions import db
from app.models.enums import DecisaoAprovacao, StatusFicha
from app.utils.time import utcnow


class Ficha(db.Model):
    __tablename__ = "fichas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    atendimento_id = Column(Integer, ForeignKey("atendimentos.id"), nullable=False)
    tipo = Column(String(50), nullable=False)
    status = Column(Enum(StatusFicha), nullable=False, default=StatusFicha.RASCUNHO)
    versao = Column(Integer, nullable=False, default=1)
    criada_em = Column(DateTime, nullable=False, default=utcnow)
    enviada_em = Column(DateTime, nullable=True)
    aprovada_em = Column(DateTime, nullable=True)

    atendimento = relationship("Atendimento", back_populates="fichas")
    semiologia = relationship(
        "FichaSemiologia", back_populates="ficha", uselist=False, cascade="all, delete-orphan"
    )
    aprovacoes = relationship("Aprovacao", back_populates="ficha", order_by="Aprovacao.criado_em, Aprovacao.id")
    historico_status = relationship(
        "HistoricoStatusFicha",
        back_populates="ficha",
        order_by="HistoricoStatusFicha.criado_em, HistoricoStatusFicha.id",
        cascade="all, delete-orphan",
    )

    @property
    def paciente(self):
        return self.atendimento.prontuario.paciente

    @property
    def aluno(self):
        return self.atendimento.aluno

    @property
    def ultima_decisao(self) -> Aprovacao | None:
        """Decisão que deixou a ficha no status atual (vazia em rascunho e enquanto aguarda revisão)."""
        for aprovacao in reversed(self.aprovacoes):
            if aprovacao.decisao.value == self.status.value:
                return aprovacao
        return None


class FichaSemiologia(db.Model):
    __tablename__ = "fichas_semiologia"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ficha_id = Column(Integer, ForeignKey("fichas.id"), nullable=False, unique=True)
    queixa_principal = Column(Text, nullable=True)
    historia_doenca_atual = Column(Text, nullable=True)
    antecedentes_familiares = Column(Text, nullable=True)
    medicamentos_alergias = Column(Text, nullable=True)
    habitos_historia_odontologica = Column(Text, nullable=True)
    observacoes_gerais = Column(Text, nullable=True)
    diagnostico = Column(Text, nullable=True)
    plano_tratamento = Column(Text, nullable=True)
    necessita_encaminhamento = Column(Boolean, default=False)
    especialidade_encaminhamento_id = Column(Integer, ForeignKey("especialidades.id"), nullable=True)
    motivo_encaminhamento = Column(Text, nullable=True)

    ficha = relationship("Ficha", back_populates="semiologia")
    especialidade_encaminhamento = relationship("Especialidade")

    @property
    def especialidade_encaminhamento_nome(self) -> str | None:
        especialidade = self.especialidade_encaminhamento
        return especialidade.nome if especialidade is not None else None


class Aprovacao(db.Model):
    """Cada decisão do professor (aprovar / solicitar correção) é um novo registro."""

    __tablename__ = "aprovacoes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ficha_id = Column(Integer, ForeignKey("fichas.id"), nullable=False)
    professor_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    decisao = Column(Enum(DecisaoAprovacao), nullable=False)
    observacao = Column(Text, nullable=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)

    ficha = relationship("Ficha", back_populates="aprovacoes")
    professor = relationship("Usuario")

    @property
    def professor_nome(self) -> str | None:
        return self.professor.nome if self.professor is not None else None


class HistoricoStatusFicha(db.Model):
    """Rastreabilidade das mudanças de estado da ficha."""

    __tablename__ = "historico_status_ficha"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ficha_id = Column(Integer, ForeignKey("fichas.id"), nullable=False)
    status_anterior = Column(String(50), nullable=True)
    status_novo = Column(String(50), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    criado_em = Column(DateTime, nullable=False, default=utcnow)

    ficha = relationship("Ficha", back_populates="historico_status")
    usuario = relationship("Usuario")

    @property
    def usuario_nome(self) -> str | None:
        return self.usuario.nome if self.usuario is not None else None
