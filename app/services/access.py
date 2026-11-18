"""Regras de acesso a atendimentos, compartilhadas por vários serviços.

- Só o aluno responsável altera o atendimento e o que pertence a ele.
- Professor e admin podem consultar; recepção não acessa dados clínicos.
- Atendimento finalizado vira somente leitura (exceto o fluxo de revisão das fichas).
"""
from __future__ import annotations

from app.errors import BadRequestError, ForbiddenError, NotFoundError
from app.models import Atendimento, PerfilUsuario, Usuario
from app.repositories.atendimentos import AtendimentoRepository

_atendimentos = AtendimentoRepository()


def get_atendimento(atendimento_id: int) -> Atendimento:
    atendimento = _atendimentos.get(atendimento_id)
    if atendimento is None:
        raise NotFoundError("Atendimento não encontrado.")
    return atendimento


def ensure_owner(user: Usuario, atendimento: Atendimento, message: str | None = None) -> None:
    if atendimento.aluno_id != user.id:
        raise ForbiddenError(message or "Apenas o aluno responsável pode alterar este atendimento.")


def ensure_open(atendimento: Atendimento) -> None:
    if atendimento.finalizado:
        raise BadRequestError("Atendimento finalizado não pode mais ser alterado.")


def get_atendimento_owned(user: Usuario, atendimento_id: int, *, editable: bool = True,
                          message: str | None = None) -> Atendimento:
    atendimento = get_atendimento(atendimento_id)
    ensure_owner(user, atendimento, message)
    if editable:
        ensure_open(atendimento)
    return atendimento


def ensure_can_view(user: Usuario, atendimento: Atendimento) -> None:
    """Aluno vê apenas os próprios atendimentos; professor/admin veem todos."""
    if user.perfil == PerfilUsuario.ALUNO and atendimento.aluno_id != user.id:
        raise ForbiddenError("Você só pode consultar os seus próprios atendimentos.")
    if user.perfil == PerfilUsuario.RECEPCAO:
        raise ForbiddenError()
