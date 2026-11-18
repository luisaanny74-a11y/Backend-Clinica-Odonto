from __future__ import annotations

from pydantic import Field

from app.schemas.common import InputSchema, OutputSchema


class EspecialidadeCreate(InputSchema):
    nome: str = Field(min_length=2, max_length=100)
    ativo: bool = True


class EspecialidadeUpdate(InputSchema):
    nome: str | None = Field(default=None, min_length=2, max_length=100)
    ativo: bool | None = None


class EspecialidadeOut(OutputSchema):
    id: int
    nome: str
    ativo: bool
