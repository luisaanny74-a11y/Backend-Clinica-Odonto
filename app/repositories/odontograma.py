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

    def situacoes(self, prontuario_id: int) -> dict[int, str]:
        """Situação dos atendimentos do prontuário com alguma ficha que já saiu do rascunho."""
        situacoes: dict[int, str] = {}
        for atendimento_id, status in db.session.execute(
            select(Ficha.atendimento_id, Ficha.status)
            .join(Atendimento, Atendimento.id == Ficha.atendimento_id)
            .where(Atendimento.prontuario_id == prontuario_id, Ficha.status != StatusFicha.RASCUNHO)
        ):
            # uma ficha aprovada trava o atendimento inteiro
            if status == StatusFicha.APROVADA:
                situacoes[atendimento_id] = "APROVADA"
            else:
                situacoes.setdefault(atendimento_id, "EM_REVISAO")
        return situacoes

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
