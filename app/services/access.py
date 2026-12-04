"""Regras de acesso a atendimentos, compartilhadas por vários serviços.

- Só o aluno responsável altera o atendimento e o que pertence a ele.
- Professor e admin podem consultar; recepção não acessa dados clínicos.
- Rascunho é só do aluno: o professor só recebe o que já foi enviado alguma vez.
- Atendimento finalizado vira somente leitura (exceto o fluxo de revisão das fichas).
"""
from __future__ import annotations

from app.errors import BadRequestError, ForbiddenError, NotFoundError
from app.models import Atendimento, Ficha, PerfilUsuario, StatusFicha, Usuario
from app.repositories.atendimentos import AtendimentoRepository

_atendimentos = AtendimentoRepository()


class _SemRascunhos:
    """O mesmo atendimento, como se as fichas em rascunho não existissem."""

    def __init__(self, atendimento: Atendimento):
        self._atendimento = atendimento
        self.fichas = [f for f in atendimento.fichas if f.status != StatusFicha.RASCUNHO]

    def __getattr__(self, name: str):
        # ficha_id, status e observacao_correcao são recalculados só com as fichas visíveis
        prop = getattr(Atendimento, name, None)
        return prop.fget(self) if isinstance(prop, property) else getattr(self._atendimento, name)


class _DeOutroAluno:
    """O atendimento de um colega: sem o retorno do professor, só quem aprovou."""

    observacao_correcao = None

    def __init__(self, atendimento: Atendimento):
        self._atendimento = atendimento

    @property
    def ultima_decisao(self):
        aprovada = self._atendimento.status == StatusFicha.APROVADA
        return self._atendimento.ultima_decisao if aprovada else None

    def __getattr__(self, name: str):
        return getattr(self._atendimento, name)


def ficha_visible(user: Usuario, ficha: Ficha) -> bool:
    return user.perfil != PerfilUsuario.PROFESSOR or ficha.status != StatusFicha.RASCUNHO


def visible_atendimentos(user: Usuario, atendimentos: list[Atendimento]) -> list:
    """Professor: sem rascunhos. Aluno: sem o retorno do professor aos colegas."""
    if user.perfil == PerfilUsuario.ALUNO:
        return [item if item.aluno_id == user.id else _DeOutroAluno(item) for item in atendimentos]
    if user.perfil != PerfilUsuario.PROFESSOR:
        return atendimentos
    return [item for item in map(_SemRascunhos, atendimentos) if item.fichas]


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
    """Aluno vê só os próprios atendimentos; professor, só os já enviados; admin vê todos."""
    if user.perfil == PerfilUsuario.ALUNO and atendimento.aluno_id != user.id:
        raise ForbiddenError("Você só pode consultar os seus próprios atendimentos.")
    if user.perfil == PerfilUsuario.RECEPCAO:
        raise ForbiddenError()
    if not visible_atendimentos(user, [atendimento]):
        raise NotFoundError("Atendimento não encontrado.")
