from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Aprovacao, Ficha, HistoricoStatusFicha, StatusFicha
from app.repositories.base import BaseRepository


class FichaRepository(BaseRepository[Ficha]):
    model = Ficha

    def list(self, *, status: StatusFicha | None = None) -> list[Ficha]:
        stmt = select(Ficha).options(selectinload(Ficha.semiologia)).order_by(Ficha.id)
        if status is not None:
            stmt = stmt.where(Ficha.status == status)
        return list(db.session.scalars(stmt))

    def add_history(self, ficha: Ficha, *, anterior: StatusFicha | None, novo: StatusFicha, usuario_id: int) -> None:
        db.session.add(
            HistoricoStatusFicha(
                ficha=ficha,
                status_anterior=anterior.value if anterior else None,
                status_novo=novo.value,
                usuario_id=usuario_id,
            )
        )

    def add_aprovacao(self, aprovacao: Aprovacao) -> Aprovacao:
        db.session.add(aprovacao)
        return aprovacao

    def list_aprovacoes(self, ficha_id: int) -> list[Aprovacao]:
        return list(
            db.session.scalars(select(Aprovacao).where(Aprovacao.ficha_id == ficha_id).order_by(Aprovacao.id))
        )

    def list_historico(self, ficha_id: int) -> list[HistoricoStatusFicha]:
        return list(
            db.session.scalars(
                select(HistoricoStatusFicha)
                .where(HistoricoStatusFicha.ficha_id == ficha_id)
                .order_by(HistoricoStatusFicha.id)
            )
        )
