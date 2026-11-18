"""Informações clínicas compartilhadas do paciente: alergias, medicamentos, condições médicas."""
from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.enums import TipoAlergia
from app.schemas.common import InputSchema, OptStr, OutputSchema


# --- Alergias ---------------------------------------------------------------
class AlergiaCreate(InputSchema):
    tipo: TipoAlergia
    agente: str = Field(min_length=2, max_length=150)
    reacao: OptStr = None


class AlergiaUpdate(InputSchema):
    tipo: TipoAlergia | None = None
    agente: str | None = Field(default=None, min_length=2, max_length=150)
    reacao: OptStr = None
    ativa: bool | None = None


class AlergiaOut(OutputSchema):
    id: int
    tipo: TipoAlergia
    agente: str
    reacao: str | None = None
    ativa: bool
    criado_em: datetime


# --- Medicamentos -----------------------------------------------------------
class MedicamentoCreate(InputSchema):
    nome: str = Field(min_length=2, max_length=150)
    dosagem: OptStr = Field(default=None, max_length=100)
    frequencia: OptStr = Field(default=None, max_length=100)
    observacao: OptStr = None


class MedicamentoUpdate(InputSchema):
    nome: str | None = Field(default=None, min_length=2, max_length=150)
    dosagem: OptStr = Field(default=None, max_length=100)
    frequencia: OptStr = Field(default=None, max_length=100)
    observacao: OptStr = None
    ativo: bool | None = None


class MedicamentoOut(OutputSchema):
    id: int
    nome: str
    dosagem: str | None = None
    frequencia: str | None = None
    observacao: str | None = None
    ativo: bool
    criado_em: datetime


# --- Condições médicas ------------------------------------------------------
class CondicaoMedicaOut(OutputSchema):
    """Item do catálogo de condições médicas."""

    id: int
    nome: str


class CondicaoPacienteCreate(InputSchema):
    condicao_id: int = Field(ge=1)
    observacao: OptStr = None


class CondicaoPacienteUpdate(InputSchema):
    observacao: OptStr = None
    ativo: bool | None = None


class CondicaoPacienteOut(OutputSchema):
    id: int
    condicao_id: int
    ativo: bool
    observacao: str | None = None
    registrado_em: datetime
    condicao: CondicaoMedicaOut


class IncluirInativosQuery(InputSchema):
    incluir_inativos: bool = False
