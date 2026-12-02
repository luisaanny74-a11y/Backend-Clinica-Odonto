from __future__ import annotations

from datetime import datetime

from app.schemas.common import OutputSchema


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
    avaliacoes_total: int
    fichas_aprovadas: int
    correcoes_solicitadas: int
    ultima_avaliacao_em: datetime | None = None


class DashboardCoordenacaoOut(OutputSchema):
    alunos: list[DesempenhoAlunoOut]
    professores: list[DesempenhoProfessorOut]
