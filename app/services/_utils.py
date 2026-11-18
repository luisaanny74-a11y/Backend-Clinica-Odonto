from __future__ import annotations

from typing import Iterable

from app.errors import UnprocessableError


def ensure_not_null(changes: dict, fields: Iterable[str]) -> None:
    """Campos obrigatórios no banco não podem ser zerados com `null`."""
    errors = [
        {"campo": field, "mensagem": "Este campo não pode ser nulo."}
        for field in fields
        if field in changes and changes[field] is None
    ]
    if errors:
        raise UnprocessableError("Dados inválidos. Revise os campos informados.", errors=errors)


def apply_changes(entity, changes: dict, *, non_nullable: Iterable[str] = ()) -> None:
    """Aplica `changes` (de `model_dump(exclude_unset=True)`) na entidade."""
    ensure_not_null(changes, non_nullable)
    for field, value in changes.items():
        setattr(entity, field, value)


def field_error(field: str, message: str) -> UnprocessableError:
    return UnprocessableError(
        "Dados inválidos. Revise os campos informados.", errors=[{"campo": field, "mensagem": message}]
    )
