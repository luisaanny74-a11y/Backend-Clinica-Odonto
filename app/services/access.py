"""Regras de acesso a atendimentos, compartilhadas por vários serviços.

- Só o aluno responsável altera o atendimento e o que pertence a ele.
- Professor e admin podem consultar; recepção não acessa dados clínicos.
- Rascunho é só do aluno: o professor só recebe o que já foi enviado alguma vez.
- Sinais vitais e odontograma ficam bloqueados com a ficha em revisão ou aprovada.
- Atendimento finalizado vira somente leitura (exceto o fluxo de revisão das fichas).
"""
from __future__ import annotations

from types import SimpleNamespace

from app.errors import BadRequestError, ForbiddenError, NotFoundError
from app.models import Atendimento, Ficha, PerfilUsuario, StatusFicha, Usuario
from app.repositories.atendimentos import AtendimentoRepository
from app.repositories.fichas import FichaRepository
from app.services import ficha_workflow as workflow

_fichas = FichaRepository()
_atendimentos = AtendimentoRepository()


def _sem_observacao(decisao):
    """A decisão do professor sem o comentário: o colega só vê quem aprovou."""
    if decisao is None:
        return None
    return SimpleNamespace(
        professor_nome=decisao.professor_nome, decisao=decisao.decisao,
        observacao=None, criado_em=decisao.criado_em,
    )


class _SemRascunhos:
    """O mesmo atendimento, como se as fichas em rascunho não existissem."""

    def __init__(self, atendimento: Atendimento):
        self._atendimento = atendimento
        self.fichas = [f for f in atendimento.fichas if f.status != StatusFicha.RASCUNHO]

    def __getattr__(self, name: str):
        # ficha_id, status e observacao_correcao são recalculados só com as fichas visíveis
        prop = getattr(Atendimento, name, None)
        return prop.fget(self) if isinstance(prop, property) else getattr(self._atendimento, name)


class FichaDeOutroAluno:
    """A ficha aprovada de um colega: sem dizer se ela já foi reaberta."""

    reabertura = None

    def __init__(self, ficha: Ficha):
        self._ficha = ficha

    @property
    def ultima_decisao(self):
        return _sem_observacao(self._ficha.ultima_decisao)

    @property
    def aluno(self):
        aluno = self._ficha.aluno
        return SimpleNamespace(id=aluno.id, nome=aluno.nome, matricula=aluno.matricula, ativo=None)

    def __getattr__(self, name: str):
        return getattr(self._ficha, name)


class _DeOutroAluno:
    """O atendimento de um colega: sem o retorno do professor, só quem aprovou."""

    observacao_correcao = None
    reabertura = None
    aluno_ativo = None

    def __init__(self, atendimento: Atendimento):
        self._atendimento = atendimento

    @property
    def ultima_decisao(self):
        aprovada = self._atendimento.status == StatusFicha.APROVADA
        return _sem_observacao(self._atendimento.ultima_decisao) if aprovada else None

    def __getattr__(self, name: str):
        return getattr(self._atendimento, name)


def is_reviewer(user: Usuario) -> bool:
    """Quem revisa fichas: o professor e a Responsável Técnica (nenhum dos dois vê rascunhos)."""
    return user.perfil in (PerfilUsuario.PROFESSOR, PerfilUsuario.RESPONSAVEL_TECNICA)


def ficha_visible(user: Usuario, ficha: Ficha) -> bool:
    return not is_reviewer(user) or ficha.status != StatusFicha.RASCUNHO


def ficha_readable(user: Usuario, ficha: Ficha) -> bool:
    """Pode ler o conteúdo: o aluno lê as próprias e, dos colegas, só as aprovadas."""
    if user.perfil == PerfilUsuario.ALUNO:
        return ficha.atendimento.aluno_id == user.id or ficha.status == StatusFicha.APROVADA
    return user.perfil != PerfilUsuario.RECEPCAO and ficha_visible(user, ficha)


def visible_atendimentos(user: Usuario, atendimentos: list[Atendimento]) -> list:
    """Aluno: os próprios e, dos colegas, só os aprovados. Professor e Responsável Técnica: sem rascunhos."""
    if user.perfil == PerfilUsuario.ALUNO:
        return [
            item if item.aluno_id == user.id else _DeOutroAluno(item)
            for item in atendimentos
            if item.aluno_id == user.id or item.status == StatusFicha.APROVADA
        ]
    if not is_reviewer(user):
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


def get_atendimento_for_records(user: Usuario, atendimento_id: int, message: str | None = None) -> Atendimento:
    """Para mudar sinais vitais e odontograma: nada pode estar em revisão ou aprovado."""
    atendimento = get_atendimento_owned(user, atendimento_id, message=message)
    if not all(workflow.is_editable(ficha.status) for ficha in _fichas.lock_by_atendimento(atendimento_id)):
        raise BadRequestError(
            "Sinais vitais e odontograma só podem mudar com a ficha em rascunho ou em correção."
        )
    return atendimento


def ensure_can_view(user: Usuario, atendimento: Atendimento) -> None:
    """Aluno vê só os próprios atendimentos; professor, só os já enviados; admin vê todos."""
    if user.perfil == PerfilUsuario.ALUNO and atendimento.aluno_id != user.id:
        raise ForbiddenError("Você só pode consultar os seus próprios atendimentos.")
    if user.perfil == PerfilUsuario.RECEPCAO:
        raise ForbiddenError()
    if not visible_atendimentos(user, [atendimento]):
        raise NotFoundError("Atendimento não encontrado.")
