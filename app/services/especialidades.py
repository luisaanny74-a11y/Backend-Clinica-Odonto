from __future__ import annotations

from app import database
from app.errors import ConflictError, NotFoundError
from app.models import Especialidade
from app.repositories.atendimentos import EspecialidadeRepository
from app.schemas.especialidade import EspecialidadeCreate, EspecialidadeUpdate
from app.services._utils import apply_changes


class EspecialidadeService:
    def __init__(self, especialidades=None):
        self.especialidades = especialidades or EspecialidadeRepository()

    def _get(self, especialidade_id: int) -> Especialidade:
        item = self.especialidades.get(especialidade_id)
        if item is None:
            raise NotFoundError("Especialidade não encontrada.")
        return item

    def _ensure_name_available(self, nome: str, ignore_id: int | None = None) -> None:
        other = self.especialidades.get_by_nome(nome)
        if other is not None and other.id != ignore_id:
            raise ConflictError("Já existe uma especialidade com este nome.")

    def list(self) -> list[Especialidade]:
        return self.especialidades.list_all()

    def get(self, especialidade_id: int) -> Especialidade:
        return self._get(especialidade_id)

    def create(self, data: EspecialidadeCreate) -> Especialidade:
        self._ensure_name_available(data.nome)
        item = self.especialidades.add(Especialidade(nome=data.nome, ativo=data.ativo))
        database.commit("Já existe uma especialidade com este nome.")
        return item

    def update(self, especialidade_id: int, data: EspecialidadeUpdate) -> Especialidade:
        item = self._get(especialidade_id)
        changes = data.model_dump(exclude_unset=True)
        if "nome" in changes and changes["nome"] is not None:
            self._ensure_name_available(changes["nome"], ignore_id=item.id)
        apply_changes(item, changes, non_nullable=("nome", "ativo"))
        database.commit("Já existe uma especialidade com este nome.")
        return item

    def delete(self, especialidade_id: int) -> None:
        item = self._get(especialidade_id)
        self.especialidades.delete(item)
        database.commit("A especialidade já foi utilizada em atendimentos e não pode ser excluída. Inative-a em vez disso.")
