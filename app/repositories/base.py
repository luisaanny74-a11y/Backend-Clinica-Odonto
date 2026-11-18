"""Repositório base: acesso a dados via sessão do SQLAlchemy.

Repositórios só consultam e preparam mudanças (add/delete). Regras de negócio
ficam nos serviços; a confirmação da transação é `app.database.commit()`.
"""
from __future__ import annotations

from typing import Generic, TypeVar

from app.extensions import db

T = TypeVar("T")


class BaseRepository(Generic[T]):
    model: type[T]

    def get(self, id_: int) -> T | None:
        return db.session.get(self.model, id_)

    def add(self, entity: T) -> T:
        db.session.add(entity)
        return entity

    def delete(self, entity: T) -> None:
        db.session.delete(entity)

    @staticmethod
    def refresh(entity) -> None:
        db.session.refresh(entity)
