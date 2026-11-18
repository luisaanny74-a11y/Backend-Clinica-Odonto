"""Informações clínicas compartilhadas do paciente (alergias, medicamentos, condições médicas).

Pertencem ao paciente (não a um atendimento). Por rastreabilidade clínica,
`DELETE` apenas **inativa** o registro; o histórico é preservado.
"""
from __future__ import annotations

from app import database
from app.errors import BadRequestError, ConflictError, NotFoundError
from app.models import Alergia, CondicaoMedica, MedicamentoPaciente, PacienteCondicaoMedica
from app.repositories.pacientes import (
    AlergiaRepository,
    CondicaoMedicaRepository,
    MedicamentoRepository,
    PacienteCondicaoRepository,
    PacienteRepository,
)
from app.schemas.clinico import (
    AlergiaCreate,
    AlergiaUpdate,
    CondicaoPacienteCreate,
    CondicaoPacienteUpdate,
    MedicamentoCreate,
    MedicamentoUpdate,
)
from app.services._utils import apply_changes


class _PacienteScoped:
    def __init__(self, pacientes=None):
        self.pacientes = pacientes or PacienteRepository()

    def _ensure_paciente(self, paciente_id: int) -> None:
        if self.pacientes.get(paciente_id) is None:
            raise NotFoundError("Paciente não encontrado.")


class AlergiaService(_PacienteScoped):
    def __init__(self, alergias=None, pacientes=None):
        super().__init__(pacientes)
        self.alergias = alergias or AlergiaRepository()

    def _get(self, paciente_id: int, alergia_id: int) -> Alergia:
        self._ensure_paciente(paciente_id)
        alergia = self.alergias.get_of_paciente(paciente_id, alergia_id)
        if alergia is None:
            raise NotFoundError("Alergia não encontrada.")
        return alergia

    def list(self, paciente_id: int, *, incluir_inativos: bool = False) -> list[Alergia]:
        self._ensure_paciente(paciente_id)
        return self.alergias.list_by_paciente(paciente_id, incluir_inativas=incluir_inativos)

    def get(self, paciente_id: int, alergia_id: int) -> Alergia:
        return self._get(paciente_id, alergia_id)

    def create(self, paciente_id: int, data: AlergiaCreate) -> Alergia:
        self._ensure_paciente(paciente_id)
        alergia = self.alergias.add(Alergia(paciente_id=paciente_id, **data.model_dump()))
        database.commit()
        return alergia

    def update(self, paciente_id: int, alergia_id: int, data: AlergiaUpdate) -> Alergia:
        alergia = self._get(paciente_id, alergia_id)
        apply_changes(alergia, data.model_dump(exclude_unset=True), non_nullable=("tipo", "agente", "ativa"))
        database.commit()
        return alergia

    def deactivate(self, paciente_id: int, alergia_id: int) -> None:
        self._get(paciente_id, alergia_id).ativa = False
        database.commit()


class MedicamentoService(_PacienteScoped):
    def __init__(self, medicamentos=None, pacientes=None):
        super().__init__(pacientes)
        self.medicamentos = medicamentos or MedicamentoRepository()

    def _get(self, paciente_id: int, medicamento_id: int) -> MedicamentoPaciente:
        self._ensure_paciente(paciente_id)
        medicamento = self.medicamentos.get_of_paciente(paciente_id, medicamento_id)
        if medicamento is None:
            raise NotFoundError("Medicamento não encontrado.")
        return medicamento

    def list(self, paciente_id: int, *, incluir_inativos: bool = False) -> list[MedicamentoPaciente]:
        self._ensure_paciente(paciente_id)
        return self.medicamentos.list_by_paciente(paciente_id, incluir_inativos=incluir_inativos)

    def get(self, paciente_id: int, medicamento_id: int) -> MedicamentoPaciente:
        return self._get(paciente_id, medicamento_id)

    def create(self, paciente_id: int, data: MedicamentoCreate) -> MedicamentoPaciente:
        self._ensure_paciente(paciente_id)
        medicamento = self.medicamentos.add(MedicamentoPaciente(paciente_id=paciente_id, **data.model_dump()))
        database.commit()
        return medicamento

    def update(self, paciente_id: int, medicamento_id: int, data: MedicamentoUpdate) -> MedicamentoPaciente:
        medicamento = self._get(paciente_id, medicamento_id)
        apply_changes(medicamento, data.model_dump(exclude_unset=True), non_nullable=("nome", "ativo"))
        database.commit()
        return medicamento

    def deactivate(self, paciente_id: int, medicamento_id: int) -> None:
        self._get(paciente_id, medicamento_id).ativo = False
        database.commit()


class CondicaoPacienteService(_PacienteScoped):
    def __init__(self, vinculos=None, catalogo=None, pacientes=None):
        super().__init__(pacientes)
        self.vinculos = vinculos or PacienteCondicaoRepository()
        self.catalogo = catalogo or CondicaoMedicaRepository()

    def _get(self, paciente_id: int, vinculo_id: int) -> PacienteCondicaoMedica:
        self._ensure_paciente(paciente_id)
        vinculo = self.vinculos.get_of_paciente(paciente_id, vinculo_id)
        if vinculo is None:
            raise NotFoundError("Condição médica do paciente não encontrada.")
        return vinculo

    def list(self, paciente_id: int, *, incluir_inativos: bool = False) -> list[PacienteCondicaoMedica]:
        self._ensure_paciente(paciente_id)
        return self.vinculos.list_by_paciente(paciente_id, incluir_inativas=incluir_inativos)

    def get(self, paciente_id: int, vinculo_id: int) -> PacienteCondicaoMedica:
        return self._get(paciente_id, vinculo_id)

    def create(self, paciente_id: int, data: CondicaoPacienteCreate) -> PacienteCondicaoMedica:
        self._ensure_paciente(paciente_id)
        if self.catalogo.get(data.condicao_id) is None:
            raise NotFoundError("Condição médica não encontrada no catálogo.")
        if self.vinculos.get_active_link(paciente_id, data.condicao_id):
            raise ConflictError("Esta condição médica já está associada ao paciente.")
        vinculo = self.vinculos.add(
            PacienteCondicaoMedica(paciente_id=paciente_id, condicao_id=data.condicao_id, observacao=data.observacao)
        )
        database.commit()
        return vinculo

    def update(self, paciente_id: int, vinculo_id: int, data: CondicaoPacienteUpdate) -> PacienteCondicaoMedica:
        vinculo = self._get(paciente_id, vinculo_id)
        changes = data.model_dump(exclude_unset=True)
        if changes.get("ativo") is True and not vinculo.ativo:
            if self.vinculos.get_active_link(paciente_id, vinculo.condicao_id):
                raise BadRequestError("Já existe um vínculo ativo com esta condição médica.")
        apply_changes(vinculo, changes, non_nullable=("ativo",))
        database.commit()
        return vinculo

    def deactivate(self, paciente_id: int, vinculo_id: int) -> None:
        self._get(paciente_id, vinculo_id).ativo = False
        database.commit()


class CatalogoCondicoesMedicasService:
    def __init__(self, catalogo=None):
        self.catalogo = catalogo or CondicaoMedicaRepository()

    def list(self) -> list[CondicaoMedica]:
        return self.catalogo.list_all()
