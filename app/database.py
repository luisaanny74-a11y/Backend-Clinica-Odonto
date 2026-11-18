"""Conexão e transações com o banco de dados.

Os repositórios apenas *preparam* as mudanças na sessão (add/delete/flush).
Quem confirma a transação é o serviço, chamando `commit()` uma única vez ao
fim da regra de negócio — assim cada caso de uso é atômico.
"""
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from app.errors import ConflictError
from app.extensions import db


def commit(conflict_message: str | None = None) -> None:
    """Confirma a transação; em caso de erro faz rollback.

    Violações de integridade (chave estrangeira, unicidade) viram HTTP 409.
    `conflict_message` permite explicar o conflito ao cliente.
    """
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflictError(
            conflict_message
            or "A operação viola uma restrição de integridade "
            "(registro duplicado ou ainda referenciado por outros dados)."
        ) from exc
    except Exception:
        db.session.rollback()
        raise


def flush() -> None:
    """Envia as mudanças pendentes ao banco sem confirmar (gera IDs)."""
    db.session.flush()


def rollback() -> None:
    db.session.rollback()


def enable_sqlite_foreign_keys() -> None:
    """SQLite ignora FKs por padrão; liga para o ambiente de testes se comportar como o MySQL."""

    @event.listens_for(Engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _record):  # pragma: no cover - trivial
        if dbapi_connection.__class__.__module__.startswith("sqlite3"):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
