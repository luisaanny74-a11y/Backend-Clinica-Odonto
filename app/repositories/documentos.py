from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload, undefer

from app.extensions import db
from app.models import DocumentoProntuario
from app.repositories.base import BaseRepository


class DocumentoRepository(BaseRepository[DocumentoProntuario]):
    model = DocumentoProntuario

    def list_by_prontuario(self, prontuario_id: int) -> list[DocumentoProntuario]:
        """Mais novos primeiro, sem os removidos e sem carregar o arquivo."""
        stmt = (
            select(DocumentoProntuario)
            .where(DocumentoProntuario.prontuario_id == prontuario_id, DocumentoProntuario.removido_em.is_(None))
            .options(selectinload(DocumentoProntuario.remetente))
            .order_by(DocumentoProntuario.enviado_em.desc(), DocumentoProntuario.id.desc())
        )
        return list(db.session.scalars(stmt))

    def get_with_content(self, documento_id: int) -> DocumentoProntuario | None:
        return db.session.scalar(
            select(DocumentoProntuario)
            .where(DocumentoProntuario.id == documento_id)
            .options(undefer(DocumentoProntuario.conteudo), selectinload(DocumentoProntuario.remetente))
        )
