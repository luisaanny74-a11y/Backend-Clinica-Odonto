from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import Field, model_validator

from app.models.enums import StatusFicha
from app.schemas.common import InputSchema, OutputSchema
from app.schemas.ficha import ReaberturaOut, UltimaDecisaoOut


class AtendimentoCreate(InputSchema):
    prontuario_id: int = Field(ge=1)
    especialidade_id: int = Field(ge=1)


class AtendimentoUpdate(InputSchema):
    especialidade_id: int = Field(ge=1)


class AtendimentoOut(OutputSchema):
    id: int
    prontuario_id: int
    especialidade_id: int
    aluno_id: int
    aluno_nome: str | None = None
    aluno_ativo: bool | None = None
    paciente_id: int | None = None
    paciente_nome: str | None = None
    iniciado_em: datetime
    finalizado_em: datetime | None = None
    ficha_id: int | None = None
    status: StatusFicha | None = None
    especialidade_nome: str | None = None
    observacao_correcao: str | None = None
    ultima_decisao: UltimaDecisaoOut | None = None
    reabertura: ReaberturaOut | None = None


class MeusAtendimentosQuery(InputSchema):
    status: StatusFicha | None = None


class AtendimentosQuery(InputSchema):
    status: StatusFicha | None = None
    prontuario_id: int | None = None
    aluno_id: int | None = None


# --- Sinais vitais ------------------------------------------------------------
class SinaisVitaisIn(InputSchema):
    """Todos os campos são opcionais, mas pelo menos um deve ser informado."""

    pressao_sistolica: int | None = Field(default=None, ge=40, le=300)
    pressao_diastolica: int | None = Field(default=None, ge=20, le=200)
    pulso: int | None = Field(default=None, ge=20, le=250)
    frequencia_respiratoria: int | None = Field(default=None, ge=4, le=80)
    temperatura: float | None = Field(default=None, ge=30, le=45)      # °C
    peso: float | None = Field(default=None, ge=0.5, le=500)           # kg
    altura: float | None = Field(default=None, ge=0.3, le=2.5)         # metros
    glicemia: float | None = Field(default=None, ge=10, le=1000)       # mg/dL

    @model_validator(mode="after")
    def _at_least_one_and_consistent(self):
        if not self.model_fields_set or all(getattr(self, f) is None for f in self.model_fields_set):
            raise ValueError("Informe ao menos um sinal vital.")
        s, d = self.pressao_sistolica, self.pressao_diastolica
        if s is not None and d is not None and s <= d:
            raise ValueError("A pressão sistólica deve ser maior que a diastólica.")
        return self


class SinaisVitaisOut(OutputSchema):
    id: int
    atendimento_id: int
    pressao_sistolica: int | None = None
    pressao_diastolica: int | None = None
    pulso: int | None = None
    frequencia_respiratoria: int | None = None
    temperatura: float | None = None
    peso: float | None = None
    altura: float | None = None
    glicemia: float | None = None
    registrado_por: int
    registrado_em: datetime
