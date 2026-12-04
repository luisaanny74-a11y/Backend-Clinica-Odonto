"""Máquina de estados da ficha clínica (regra central do domínio).

    RASCUNHO -> AGUARDANDO_APROVACAO -> CORRECAO_SOLICITADA -> AGUARDANDO_APROVACAO -> APROVADA

Voltas possíveis: o aluno cancela o envio (AGUARDANDO_APROVACAO volta ao estado
anterior) e uma ficha aprovada com erro é reaberta (APROVADA -> CORRECAO_SOLICITADA).

Transições arbitrárias não são permitidas. Para adicionar um estado novo
(ex.: ARQUIVADA) basta ajustar as tabelas abaixo.
"""
from __future__ import annotations

from app.models.enums import StatusFicha as S

TRANSITIONS: dict[S, frozenset[S]] = {
    S.RASCUNHO: frozenset({S.AGUARDANDO_APROVACAO}),
    S.AGUARDANDO_APROVACAO: frozenset({S.RASCUNHO, S.CORRECAO_SOLICITADA, S.APROVADA}),
    S.CORRECAO_SOLICITADA: frozenset({S.AGUARDANDO_APROVACAO}),
    S.APROVADA: frozenset({S.CORRECAO_SOLICITADA}),  # só por reabertura, com motivo
}

# Estados em que o aluno responsável pode editar a ficha
EDITABLE: frozenset[S] = frozenset({S.RASCUNHO, S.CORRECAO_SOLICITADA})


def can_transition(atual: S, novo: S) -> bool:
    return novo in TRANSITIONS[atual]


def is_editable(status: S) -> bool:
    return status in EDITABLE
