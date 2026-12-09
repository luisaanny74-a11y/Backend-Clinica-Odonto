from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.extensions import db
from app.models.enums import StatusFicha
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

    @property
    def ficha_atual(self):
        """Ficha mais recente do atendimento, usada pelo resumo do aluno."""
        if not self.fichas:
            return None
        return max(
            self.fichas,
            key=lambda ficha: (ficha.criada_em, ficha.id),
        )

    @property
    def ficha_id(self) -> int | None:
        ficha = self.ficha_atual
        return ficha.id if ficha is not None else None

    @property
    def status(self) -> StatusFicha | None:
        ficha = self.ficha_atual
        return ficha.status if ficha is not None else None

    @property
    def observacao_correcao(self) -> str | None:
        ficha = self.ficha_atual
        if ficha is None or ficha.status != StatusFicha.CORRECAO_SOLICITADA:
            return None
        for aprovacao in reversed(ficha.aprovacoes):
            if aprovacao.observacao and aprovacao.observacao.strip():
                return aprovacao.observacao
        return None

    @property
    def ultima_decisao(self):
        ficha = self.ficha_atual
        return ficha.ultima_decisao if ficha is not None else None

    @property
    def reabertura(self):
        ficha = self.ficha_atual
        return ficha.reabertura if ficha is not None else None

    @property
    def aluno_nome(self) -> str | None:
        return self.aluno.nome if self.aluno is not None else None

    @property
    def aluno_ativo(self) -> bool | None:
        return self.aluno.ativo if self.aluno is not None else None

    @property
    def paciente_id(self) -> int | None:
        return self.prontuario.paciente_id if self.prontuario is not None else None

    @property
    def paciente_nome(self) -> str | None:
        return self.prontuario.paciente.nome_completo if self.prontuario is not None else None

    @property
    def especialidade_nome(self) -> str | None:
        return self.especialidade.nome if self.especialidade is not None else None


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
