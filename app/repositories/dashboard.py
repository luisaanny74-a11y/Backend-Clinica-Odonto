"""Consultas agregadas do dashboard da Coordenação (somente leitura)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import case, func, select

from app.extensions import db
from app.models import Aprovacao, Atendimento, DecisaoAprovacao, Ficha, PerfilUsuario, Usuario


class DashboardRepository:
    @staticmethod
    def _usuarios_ativos(*perfis: PerfilUsuario) -> list[Usuario]:
        stmt = (
            select(Usuario)
            .where(Usuario.perfil.in_(perfis), Usuario.ativo.is_(True))
            .order_by(Usuario.nome, Usuario.id)
        )
        return list(db.session.scalars(stmt))

    def alunos(self) -> list[Usuario]:
        return self._usuarios_ativos(PerfilUsuario.ALUNO)

    def professores(self) -> list[Usuario]:
        """Quem revisa fichas: professores e Responsável Técnica."""
        return self._usuarios_ativos(PerfilUsuario.PROFESSOR, PerfilUsuario.RESPONSAVEL_TECNICA)

    @staticmethod
    def atendimentos_por_aluno(desde: datetime | None = None) -> dict[int, dict]:
        """aluno_id -> {total, finalizados, ultimo}."""
        stmt = select(
            Atendimento.aluno_id,
            func.count(Atendimento.id),
            func.count(Atendimento.finalizado_em),  # COUNT(coluna) ignora NULL
            func.max(Atendimento.iniciado_em),
        ).group_by(Atendimento.aluno_id)
        if desde is not None:
            stmt = stmt.where(Atendimento.iniciado_em >= desde)
        return {
            aluno_id: {"total": total, "finalizados": finalizados, "ultimo": ultimo}
            for aluno_id, total, finalizados, ultimo in db.session.execute(stmt)
        }

    @staticmethod
    def fichas_por_aluno_e_status(desde: datetime | None = None) -> dict[int, dict[str, int]]:
        """aluno_id -> {status: quantidade} (status como string do enum)."""
        stmt = (
            select(Atendimento.aluno_id, Ficha.status, func.count(Ficha.id))
            .join(Ficha, Ficha.atendimento_id == Atendimento.id)
            .group_by(Atendimento.aluno_id, Ficha.status)
        )
        if desde is not None:
            stmt = stmt.where(Ficha.criada_em >= desde)
        result: dict[int, dict[str, int]] = {}
        for aluno_id, status, total in db.session.execute(stmt):
            result.setdefault(aluno_id, {})[status.value] = total
        return result

    @staticmethod
    def avaliacoes_por_professor(desde: datetime | None = None) -> dict[int, dict]:
        """professor_id -> {total, aprovadas, correcoes, ultima}."""
        stmt = select(
            Aprovacao.professor_id,
            func.count(Aprovacao.id),
            func.sum(case((Aprovacao.decisao == DecisaoAprovacao.APROVADA, 1), else_=0)),
            func.sum(case((Aprovacao.decisao == DecisaoAprovacao.CORRECAO_SOLICITADA, 1), else_=0)),
            func.max(Aprovacao.criado_em),
        ).group_by(Aprovacao.professor_id)
        if desde is not None:
            stmt = stmt.where(Aprovacao.criado_em >= desde)
        return {
            professor_id: {
                "total": total,
                "aprovadas": int(aprovadas or 0),
                "correcoes": int(correcoes or 0),
                "ultima": ultima,
            }
            for professor_id, total, aprovadas, correcoes, ultima in db.session.execute(stmt)
        }
