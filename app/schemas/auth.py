from __future__ import annotations

from pydantic import Field

from app.schemas.common import Email, EmailInstitucional, InputSchema, OptStr, OutputSchema, Senha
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
    email: EmailInstitucional


class RedefinirSenhaIn(InputSchema):
    email: EmailInstitucional
    codigo: str = Field(pattern=r"^\d{6}$")
    nova_senha: Senha


class AtivarContaIn(InputSchema):
    """Ativação pelo link do convite: o usuário confirma o e-mail institucional e define a senha."""

    token: str = Field(min_length=20, max_length=128)
    email: EmailInstitucional
    senha: Senha
