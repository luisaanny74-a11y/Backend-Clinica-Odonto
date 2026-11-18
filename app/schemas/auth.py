from __future__ import annotations

from pydantic import Field

from app.schemas.common import Email, InputSchema, OptStr, OutputSchema, Senha
from app.schemas.usuario import UsuarioOut


class LoginIn(InputSchema):
    email: Email
    senha: str = Field(min_length=1, max_length=200)


class TokenOut(OutputSchema):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioOut


class RegistroIn(InputSchema):
    nome: str = Field(min_length=2, max_length=150)
    email: Email
    senha: Senha
    matricula: OptStr = Field(default=None, max_length=30)


class RecuperarSenhaIn(InputSchema):
    email: Email


class RedefinirSenhaIn(InputSchema):
    email: Email
    codigo: str = Field(pattern=r"^\d{6}$")
    nova_senha: Senha
