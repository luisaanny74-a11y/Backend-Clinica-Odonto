from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Aprovacao, Atendimento, Especialidade, Ficha, Prontuario, SinaisVitais, StatusFicha
from app.repositories.base import BaseRepository


class EspecialidadeRepository(BaseRepository[Especialidade]):
    model = Especialidade

    def list_all(self, *, somente_ativas: bool = False) -> list[Especialidade]:
        stmt = select(Especialidade).order_by(Especialidade.id)
        if somente_ativas:
            stmt = stmt.where(Especialidade.ativo.is_(True))
        return list(db.session.scalars(stmt))

    def get_by_nome(self, nome: str) -> Especialidade | None:
        # `ilike` sem curingas = comparação sem diferenciar maiúsculas/minúsculas
        return db.session.scalar(select(Especialidade).where(Especialidade.nome.ilike(nome)))


class AtendimentoRepository(BaseRepository[Atendimento]):
    model = Atendimento

    def list(self, *, aluno_id: int | None = None, prontuario_id: int | None = None,
             status_ficha: StatusFicha | None = None) -> list[Atendimento]:
        stmt = (
            select(Atendimento)
            .options(
                selectinload(Atendimento.especialidade),
                selectinload(Atendimento.aluno),
                selectinload(Atendimento.prontuario).selectinload(Prontuario.paciente),
                selectinload(Atendimento.fichas).selectinload(Ficha.aprovacoes).selectinload(Aprovacao.professor),
            )
            .order_by(Atendimento.iniciado_em.desc(), Atendimento.id.desc())
        )
        if aluno_id is not None:
            stmt = stmt.where(Atendimento.aluno_id == aluno_id)
        if prontuario_id is not None:
            stmt = stmt.where(Atendimento.prontuario_id == prontuario_id)
        if status_ficha is not None:
            stmt = stmt.where(
                Atendimento.id.in_(select(Ficha.atendimento_id).where(Ficha.status == status_ficha))
            )
        return list(db.session.scalars(stmt))

    def count_fichas(self, atendimento_id: int) -> int:
        return db.session.scalar(
            select(db.func.count(Ficha.id)).where(Ficha.atendimento_id == atendimento_id)
        )


class SinaisVitaisRepository(BaseRepository[SinaisVitais]):
    model = SinaisVitais

    def list_by_atendimento(self, atendimento_id: int) -> list[SinaisVitais]:
        return list(
            db.session.scalars(
                select(SinaisVitais).where(SinaisVitais.atendimento_id == atendimento_id).order_by(SinaisVitais.id)
            )
        )

    def get_of_atendimento(self, atendimento_id: int, sinais_id: int) -> SinaisVitais | None:
        return db.session.scalar(
            select(SinaisVitais).where(SinaisVitais.id == sinais_id, SinaisVitais.atendimento_id == atendimento_id)
        )
