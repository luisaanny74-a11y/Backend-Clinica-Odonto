"""Tipos e bases compartilhados pelos schemas."""
from __future__ import annotations

from typing import Annotated

from flask import current_app
from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, EmailStr, StringConstraints

from app.utils.validators import is_institutional_email


class InputSchema(BaseModel):
    """Base dos corpos de requisição: remove espaços extras e ignora campos desconhecidos."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")


class OutputSchema(BaseModel):
    """Base das respostas: lê direto de objetos ORM."""

    model_config = ConfigDict(from_attributes=True)


def empty_to_none(value):
    if isinstance(value, str) and not value.strip():
        return None
    return value


# Texto opcional: "" vira None (o app Flutter envia campos vazios como "")
OptStr = Annotated[str | None, BeforeValidator(empty_to_none)]


def _lower(value: str) -> str:
    return value.lower()


Email = Annotated[EmailStr, AfterValidator(_lower)]


def _require_institutional(value: str) -> str:
    domains = current_app.config["INSTITUTIONAL_EMAIL_DOMAINS"]
    if not is_institutional_email(value, domains):
        raise ValueError(f"Use um e-mail institucional (ex.: matricula@{domains[0]}).")
    return value


# E-mail restrito aos domínios do grupo Ser Educacional / UNINASSAU (config INSTITUTIONAL_EMAIL_DOMAINS)
EmailInstitucional = Annotated[EmailStr, AfterValidator(_lower), AfterValidator(_require_institutional)]


def _check_password_bytes(value: str) -> str:
    # bcrypt só considera os 72 primeiros bytes
    if len(value.encode("utf-8")) > 72:
        raise ValueError("A senha deve ter no máximo 72 bytes.")
    return value


Senha = Annotated[
    str,
    StringConstraints(min_length=8, max_length=72, strip_whitespace=False),
    AfterValidator(_check_password_bytes),
]


class MessageOut(OutputSchema):
    message: str
