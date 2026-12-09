from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Aprovacao, Atendimento, Ficha, HistoricoStatusFicha, Prontuario, StatusFicha
from app.repositories.base import BaseRepository


class FichaRepository(BaseRepository[Ficha]):
    model = Ficha

    def list(self, *, status: StatusFicha | None = None) -> list[Ficha]:
        atendimento = selectinload(Ficha.atendimento)
        stmt = (
            select(Ficha)
            .options(
                selectinload(Ficha.semiologia),
                selectinload(Ficha.aprovacoes).selectinload(Aprovacao.professor),
                atendimento.selectinload(Atendimento.aluno),
                atendimento.selectinload(Atendimento.prontuario).selectinload(Prontuario.paciente),
            )
            .order_by(Ficha.id)
        )
        if status is not None:
            stmt = stmt.where(Ficha.status == status)
        return list(db.session.scalars(stmt))

    def rascunho_do_aluno(self, *, aluno_id: int, prontuario_id: int, tipo: str,
                          ignorar_ficha_id: int | None = None) -> Ficha | None:
        """Outra ficha em rascunho do mesmo tipo, do mesmo aluno, no mesmo prontuário."""
        stmt = (
            select(Ficha)
            .join(Atendimento, Atendimento.id == Ficha.atendimento_id)
            .where(
                Atendimento.aluno_id == aluno_id,
                Atendimento.prontuario_id == prontuario_id,
                Ficha.tipo == tipo,
                Ficha.status == StatusFicha.RASCUNHO,
            )
            .order_by(Ficha.id.desc())
        )
        if ignorar_ficha_id is not None:
            stmt = stmt.where(Ficha.id != ignorar_ficha_id)
        return db.session.scalars(stmt).first()

    def lock_prontuario(self, prontuario_id: int) -> None:
        """Duas criações simultâneas no mesmo prontuário esperam uma pela outra."""
        db.session.execute(select(Prontuario.id).where(Prontuario.id == prontuario_id).with_for_update())

    def get_for_update(self, ficha_id: int) -> Ficha | None:
        """Trava a ficha até o commit e relê o estado atual: só uma ação por vez."""
        return db.session.scalar(
            select(Ficha)
            .where(Ficha.id == ficha_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def lock_by_atendimento(self, atendimento_id: int) -> list[Ficha]:
        return [
            *db.session.scalars(
                select(Ficha)
                .where(Ficha.atendimento_id == atendimento_id)
                .order_by(Ficha.id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ]

    def envios_for_update(self, ficha_id: int) -> list[HistoricoStatusFicha]:
        """Envios, do mais antigo ao mais novo (leitura atual, não a do início da transação)."""
        return [
            *db.session.scalars(
                select(HistoricoStatusFicha)
                .where(
                    HistoricoStatusFicha.ficha_id == ficha_id,
                    HistoricoStatusFicha.status_novo == StatusFicha.AGUARDANDO_APROVACAO.value,
                )
                .order_by(HistoricoStatusFicha.criado_em, HistoricoStatusFicha.id)
                .with_for_update()
            )
        ]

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
            db.session.scalars(
                select(Aprovacao)
                .where(Aprovacao.ficha_id == ficha_id)
                .order_by(Aprovacao.criado_em, Aprovacao.id)
            )
        )

    def list_historico(self, ficha_id: int) -> list[HistoricoStatusFicha]:
        return list(
            db.session.scalars(
                select(HistoricoStatusFicha)
                .where(HistoricoStatusFicha.ficha_id == ficha_id)
                .order_by(HistoricoStatusFicha.criado_em, HistoricoStatusFicha.id)
            )
        )
