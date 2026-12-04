from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.models.enums import FaceDente
from app.schemas.common import InputSchema, OptStr, OutputSchema
from app.utils.validators import is_valid_tooth


def _check_tooth(value: int | None) -> int | None:
    if value is not None and not is_valid_tooth(value):
        raise ValueError("Número de dente inválido (use a numeração FDI, ex.: 11-48 ou 51-85).")
    return value


class RegistroCreate(InputSchema):
    numero_dente: int
    face: FaceDente
    condicao_id: int = Field(ge=1)
    observacao: OptStr = None

    _validate_tooth = field_validator("numero_dente")(_check_tooth)


class RegistroUpdate(InputSchema):
    numero_dente: int | None = None
    face: FaceDente | None = None
    condicao_id: int | None = Field(default=None, ge=1)
    observacao: OptStr = None

    _validate_tooth = field_validator("numero_dente")(_check_tooth)


class RegistroOut(OutputSchema):
    id: int
    odontograma_id: int
    atendimento_id: int
    numero_dente: int
    face: FaceDente
    condicao_id: int
    observacao: str | None = None
    registrado_por: int
    registrado_em: datetime


class RegistroDoProntuarioOut(RegistroOut):
    # RASCUNHO (nunca enviada), EM_REVISAO (enviada ou em correção) ou APROVADA
    situacao: Literal["RASCUNHO", "EM_REVISAO", "APROVADA"]


class OdontogramaOut(OutputSchema):
    id: int | None = None
    prontuario_id: int
    criado_em: datetime | None = None
    registros: list[RegistroDoProntuarioOut] = Field(default_factory=list)


class CondicaoOdontologicaOut(OutputSchema):
    id: int
    codigo: str
    nome: str
    ativo: bool
