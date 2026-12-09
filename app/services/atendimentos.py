from __future__ import annotations

from app import database
from app.errors import BadRequestError, ConflictError, NotFoundError
from app.models import Atendimento, PerfilUsuario, SinaisVitais, StatusFicha, Usuario
from app.repositories.atendimentos import AtendimentoRepository, EspecialidadeRepository, SinaisVitaisRepository
from app.repositories.fichas import FichaRepository
from app.repositories.pacientes import ProntuarioRepository
from app.schemas.atendimento import (
    AtendimentoCreate,
    AtendimentosQuery,
    AtendimentoUpdate,
    MeusAtendimentosQuery,
    SinaisVitaisIn,
)
from app.services import access
from app.services._utils import apply_changes, field_error
from app.utils.time import utcnow


class AtendimentoService:
    def __init__(self, atendimentos=None, prontuarios=None, especialidades=None, fichas=None):
        self.fichas = fichas or FichaRepository()
        self.atendimentos = atendimentos or AtendimentoRepository()
        self.prontuarios = prontuarios or ProntuarioRepository()
        self.especialidades = especialidades or EspecialidadeRepository()

    def _require_active_specialty(self, especialidade_id: int) -> None:
        especialidade = self.especialidades.get(especialidade_id)
        if especialidade is None:
            raise NotFoundError("Especialidade não encontrada.")
        if not especialidade.ativo:
            raise BadRequestError("A especialidade informada está inativa.")

    # --- CRUD ---------------------------------------------------------------------
    def create(self, aluno: Usuario, data: AtendimentoCreate) -> Atendimento:
        # O aluno responsável vem do JWT; o cliente nunca informa `aluno_id`.
        if self.prontuarios.get(data.prontuario_id) is None:
            raise NotFoundError("Prontuário não encontrado.")
        self._require_active_specialty(data.especialidade_id)
        atendimento = self.atendimentos.add(
            Atendimento(prontuario_id=data.prontuario_id, especialidade_id=data.especialidade_id, aluno_id=aluno.id)
        )
        database.commit()
        return atendimento

    def list_mine(self, aluno: Usuario, query: MeusAtendimentosQuery) -> list[Atendimento]:
        return self.atendimentos.list(aluno_id=aluno.id, status_ficha=query.status)

    def list(self, user: Usuario, query: AtendimentosQuery) -> list[Atendimento]:
        if access.is_reviewer(user) and query.status == StatusFicha.RASCUNHO:
            return []
        atendimentos = self.atendimentos.list(
            aluno_id=query.aluno_id, prontuario_id=query.prontuario_id, status_ficha=query.status
        )
        return access.visible_atendimentos(user, atendimentos)

    def get(self, user: Usuario, atendimento_id: int) -> Atendimento:
        atendimento = access.get_atendimento(atendimento_id)
        access.ensure_can_view(user, atendimento)
        return access.visible_atendimentos(user, [atendimento])[0]

    def update(self, aluno: Usuario, atendimento_id: int, data: AtendimentoUpdate) -> Atendimento:
        atendimento = access.get_atendimento_owned(aluno, atendimento_id)
        self._require_active_specialty(data.especialidade_id)
        if atendimento.especialidade_id != data.especialidade_id and any(
            ficha.status != StatusFicha.RASCUNHO or ficha.enviada_em is not None
            for ficha in self.fichas.lock_by_atendimento(atendimento.id)
        ):
            raise ConflictError("A especialidade não pode ser trocada depois que a ficha foi enviada para revisão.")
        atendimento.especialidade_id = data.especialidade_id
        database.commit()
        return atendimento

    def finalize(self, aluno: Usuario, atendimento_id: int) -> Atendimento:
        atendimento = access.get_atendimento_owned(aluno, atendimento_id, editable=False)
        if atendimento.finalizado:
            raise BadRequestError("Este atendimento já foi finalizado.")
        atendimento.finalizado_em = utcnow()
        database.commit()
        return atendimento

    def delete(self, user: Usuario, atendimento_id: int) -> None:
        atendimento = access.get_atendimento(atendimento_id)
        if user.perfil != PerfilUsuario.ADMIN:
            access.ensure_owner(user, atendimento, "Apenas o aluno responsável (ou um administrador) pode excluir o atendimento.")
        if self.atendimentos.count_fichas(atendimento.id) > 0:
            raise ConflictError("O atendimento possui fichas clínicas e não pode ser excluído.")
        self.atendimentos.delete(atendimento)
        database.commit("O atendimento possui registros clínicos vinculados e não pode ser excluído.")


class SinaisVitaisService:
    """Sinais vitais pertencem ao atendimento."""

    def __init__(self, sinais=None):
        self.sinais = sinais or SinaisVitaisRepository()

    def _get(self, atendimento_id: int, sinais_id: int) -> SinaisVitais:
        item = self.sinais.get_of_atendimento(atendimento_id, sinais_id)
        if item is None:
            raise NotFoundError("Registro de sinais vitais não encontrado.")
        return item

    def create(self, aluno: Usuario, atendimento_id: int, data: SinaisVitaisIn) -> SinaisVitais:
        access.get_atendimento_for_records(aluno, atendimento_id, "Apenas o aluno responsável pode registrar os sinais vitais.")
        item = self.sinais.add(
            SinaisVitais(atendimento_id=atendimento_id, registrado_por=aluno.id, **data.model_dump(exclude_none=True))
        )
        database.commit()
        return item

    def list(self, user: Usuario, atendimento_id: int) -> list[SinaisVitais]:
        access.ensure_can_view(user, access.get_atendimento(atendimento_id))
        return self.sinais.list_by_atendimento(atendimento_id)

    def get(self, user: Usuario, atendimento_id: int, sinais_id: int) -> SinaisVitais:
        access.ensure_can_view(user, access.get_atendimento(atendimento_id))
        return self._get(atendimento_id, sinais_id)

    def update(self, aluno: Usuario, atendimento_id: int, sinais_id: int, data: SinaisVitaisIn) -> SinaisVitais:
        access.get_atendimento_for_records(aluno, atendimento_id)
        item = self._get(atendimento_id, sinais_id)
        apply_changes(item, data.model_dump(exclude_unset=True, exclude_none=True))
        # a coerência da pressão precisa valer também para o valor *resultante* da mesclagem
        if (
            item.pressao_sistolica is not None
            and item.pressao_diastolica is not None
            and item.pressao_sistolica <= item.pressao_diastolica
        ):
            database.rollback()
            raise field_error("pressao_sistolica", "A pressão sistólica deve ser maior que a diastólica.")
        database.commit()
        return item

    def delete(self, aluno: Usuario, atendimento_id: int, sinais_id: int) -> None:
        access.get_atendimento_for_records(aluno, atendimento_id)
        self.sinais.delete(self._get(atendimento_id, sinais_id))
        database.commit()
