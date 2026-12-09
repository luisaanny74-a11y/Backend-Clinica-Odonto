from __future__ import annotations

from datetime import datetime

from pydantic import Field, field_validator

from app.models.enums import PerfilUsuario
from app.schemas.common import Email, EmailInstitucional, InputSchema, OptStr, OutputSchema, Senha


class UsuarioOut(OutputSchema):
    id: int
    nome: str
    email: str
    matricula: str | None = None
    perfil: PerfilUsuario
    ativo: bool


class UsuarioDetailOut(UsuarioOut):
    criado_em: datetime
    atualizado_em: datetime


class UsuarioCreate(InputSchema):
    nome: str = Field(min_length=2, max_length=150)
    email: Email
    senha: Senha
    matricula: OptStr = Field(default=None, max_length=30)
    perfil: PerfilUsuario


class UsuarioConviteCreate(InputSchema):
    """Cadastro pela Coordenação: o usuário recebe um link para ativar a conta e definir a senha."""

    nome: str = Field(min_length=2, max_length=150)
    email: EmailInstitucional
    matricula: OptStr = Field(default=None, max_length=30)
    perfil: PerfilUsuario


class UsuarioUpdate(InputSchema):
    """Atualização parcial (campos omitidos são preservados)."""

    nome: str | None = Field(default=None, min_length=2, max_length=150)
    email: Email | None = None
    senha: Senha | None = None
    matricula: OptStr = Field(default=None, max_length=30)
    perfil: PerfilUsuario | None = None


class UsuarioStatusUpdate(InputSchema):
    ativo: bool


class AlunoSimplesOut(OutputSchema):
    """Lista enxuta de alunos ativos (para quem revisa fichas escolher um aluno)."""

    id: int
    nome: str
    matricula: str | None = None
    email: str


class AlunosQuery(InputSchema):
    ativo: bool = True

    @field_validator("ativo")
    @classmethod
    def _so_ativos(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Só os alunos ativos podem ser listados.")
        return value


class UsuarioListQuery(InputSchema):
    perfil: PerfilUsuario | None = None
    ativo: bool | None = None
    busca: str | None = None
