from __future__ import annotations

from sqlalchemy import select

from app.extensions import db
from app.models import Atendimento, CondicaoOdontologica, Ficha, Odontograma, OdontogramaRegistro, StatusFicha
from app.repositories.base import BaseRepository


class OdontogramaRepository(BaseRepository[Odontograma]):
    model = Odontograma

    def get_by_prontuario(self, prontuario_id: int) -> Odontograma | None:
        return db.session.scalar(
            select(Odontograma).where(Odontograma.prontuario_id == prontuario_id).order_by(Odontograma.id).limit(1)
        )


class RegistroOdontogramaRepository(BaseRepository[OdontogramaRegistro]):
    model = OdontogramaRegistro

    def list_by_atendimento(self, atendimento_id: int) -> list[OdontogramaRegistro]:
        return list(
            db.session.scalars(
                select(OdontogramaRegistro)
                .where(OdontogramaRegistro.atendimento_id == atendimento_id)
                .order_by(OdontogramaRegistro.id)
            )
        )

    def atendimentos_enviados(self, prontuario_id: int) -> set[int]:
        """Atendimentos do prontuário com alguma ficha que já saiu do rascunho."""
        return set(
            db.session.scalars(
                select(Ficha.atendimento_id)
                .join(Atendimento, Atendimento.id == Ficha.atendimento_id)
                .where(Atendimento.prontuario_id == prontuario_id, Ficha.status != StatusFicha.RASCUNHO)
            )
        )

    def get_of_atendimento(self, atendimento_id: int, registro_id: int) -> OdontogramaRegistro | None:
        return db.session.scalar(
            select(OdontogramaRegistro).where(
                OdontogramaRegistro.id == registro_id, OdontogramaRegistro.atendimento_id == atendimento_id
            )
        )


class CondicaoOdontologicaRepository(BaseRepository[CondicaoOdontologica]):
    model = CondicaoOdontologica

    def list_all(self, *, somente_ativas: bool = False) -> list[CondicaoOdontologica]:
        stmt = select(CondicaoOdontologica).order_by(CondicaoOdontologica.nome)
        if somente_ativas:
            stmt = stmt.where(CondicaoOdontologica.ativo.is_(True))
        return list(db.session.scalars(stmt))

    def get_by_codigo(self, codigo: str) -> CondicaoOdontologica | None:
        return db.session.scalar(select(CondicaoOdontologica).where(CondicaoOdontologica.codigo == codigo))
