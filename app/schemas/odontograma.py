from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, field_validator

from app.models.enums import AcaoEventoOdontograma, FaceDente, TipoRegistroOdontograma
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


Motivo = Annotated[str, StringConstraints(min_length=10, max_length=500)]


class RegistroSubstituir(InputSchema):
    """Alterar uma condição aprovada. O dente é sempre o da marca aprovada."""

    numero_dente: int | None = None  # aceito (o app envia) mas ignorado
    face: FaceDente | None = None
    condicao_id: int | None = Field(default=None, ge=1)
    observacao: OptStr = None
    motivo: Motivo


class RegistroRemocao(InputSchema):
    motivo: Motivo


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
    tipo: TipoRegistroOdontograma = TipoRegistroOdontograma.MARCA
    substitui_id: int | None = None
    motivo: str | None = None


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


class MarcaSnapshot(OutputSchema):
    numero_dente: int
    face: str
    condicao_id: int
    observacao: str | None = None


class EventoOdontogramaOut(OutputSchema):
    registro_id: int
    atendimento_id: int
    acao: AcaoEventoOdontograma
    antes: MarcaSnapshot | None = None
    depois: MarcaSnapshot | None = None
    usuario_id: int
    usuario_nome: str | None = None
    criado_em: datetime
    # Situação do atendimento do evento: o app mostra no histórico do dente só o aprovado.
    situacao: Literal["RASCUNHO", "EM_REVISAO", "APROVADA"] = "RASCUNHO"


class HistoricoOdontogramaOut(OutputSchema):
    eventos: list[EventoOdontogramaOut]
