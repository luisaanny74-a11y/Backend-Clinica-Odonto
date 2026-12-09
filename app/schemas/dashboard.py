from __future__ import annotations

from datetime import datetime, timezone

from pydantic import field_validator, model_serializer

from app.models.enums import PerfilUsuario
from app.schemas.common import InputSchema, OutputSchema


class DashboardQuery(InputSchema):
    """`desde` (opcional): conta só o que aconteceu a partir desta data/hora."""

    desde: datetime | None = None

    @field_validator("desde")
    @classmethod
    def _to_utc(cls, value: datetime | None) -> datetime | None:
        # as colunas guardam UTC sem fuso
        if value is None or value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)


class FichasPorStatusOut(OutputSchema):
    rascunho: int = 0
    aguardando_aprovacao: int = 0
    correcao_solicitada: int = 0
    aprovada: int = 0


class DesempenhoAlunoOut(OutputSchema):
    id: int
    nome: str
    matricula: str | None = None
    atendimentos_total: int
    atendimentos_em_andamento: int
    atendimentos_finalizados: int
    fichas: FichasPorStatusOut
    ultimo_atendimento_em: datetime | None = None


class DesempenhoProfessorOut(OutputSchema):
    id: int
    nome: str
    perfil: PerfilUsuario | None = None
    avaliacoes_total: int
    fichas_aprovadas: int
    correcoes_solicitadas: int
    ultima_avaliacao_em: datetime | None = None


class DashboardCoordenacaoOut(OutputSchema):
    alunos: list[DesempenhoAlunoOut]
    professores: list[DesempenhoProfessorOut]
    desde: datetime | None = None

    @model_serializer(mode="wrap")
    def _omit_empty_period(self, handler):
        # confirma o período ao cliente; sem filtro, a resposta é a de sempre
        data = handler(self)
        if data.get("desde") is None:
            data.pop("desde", None)
        return data
