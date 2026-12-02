"""Dashboard da Coordenação: atuação de cada Aluno e de cada Professor nas consultas."""
from __future__ import annotations

from app.models import Usuario
from app.repositories.dashboard import DashboardRepository


class DashboardService:
    def __init__(self, repository=None):
        self.repository = repository or DashboardRepository()

    def coordenacao(self) -> dict:
        repo = self.repository
        atendimentos = repo.atendimentos_por_aluno()
        fichas = repo.fichas_por_aluno_e_status()
        avaliacoes = repo.avaliacoes_por_professor()
        return {
            "alunos": [
                self._aluno(aluno, atendimentos.get(aluno.id, {}), fichas.get(aluno.id, {}))
                for aluno in repo.alunos()
            ],
            "professores": [
                self._professor(professor, avaliacoes.get(professor.id, {}))
                for professor in repo.professores()
            ],
        }

    @staticmethod
    def _aluno(aluno: Usuario, resumo: dict, fichas: dict[str, int]) -> dict:
        total = resumo.get("total", 0)
        finalizados = resumo.get("finalizados", 0)
        return {
            "id": aluno.id,
            "nome": aluno.nome,
            "matricula": aluno.matricula,
            "atendimentos_total": total,
            "atendimentos_finalizados": finalizados,
            "atendimentos_em_andamento": total - finalizados,
            "fichas": {status.lower(): quantidade for status, quantidade in fichas.items()},
            "ultimo_atendimento_em": resumo.get("ultimo"),
        }

    @staticmethod
    def _professor(professor: Usuario, resumo: dict) -> dict:
        return {
            "id": professor.id,
            "nome": professor.nome,
            "avaliacoes_total": resumo.get("total", 0),
            "fichas_aprovadas": resumo.get("aprovadas", 0),
            "correcoes_solicitadas": resumo.get("correcoes", 0),
            "ultima_avaliacao_em": resumo.get("ultima"),
        }
