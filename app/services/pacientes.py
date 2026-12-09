from __future__ import annotations

from types import SimpleNamespace

from flask import current_app

from app import database
from app.errors import ConflictError, NotFoundError
from app.models import Paciente, PerfilUsuario, Prontuario, Usuario
from app.repositories.pacientes import PacienteRepository, ProntuarioRepository
from app.schemas.paciente import PacienteCreate, PacienteListQuery, PacienteUpdate
from app.services import access
from app.services._utils import apply_changes, field_error
from app.utils.validators import is_valid_cpf, only_digits


SEXOS = ("Feminino", "Masculino", "Outro")


def _check_sexo(valor: str | None, atual: str | None = None) -> None:
    """Só os três valores; um valor antigo reenviado sem mudança não é recusado."""
    if valor and valor != atual and valor not in SEXOS:
        raise field_error("sexo", "Escolha Feminino, Masculino ou Outro.")


class PacienteService:
    def __init__(self, pacientes=None, prontuarios=None):
        self.pacientes = pacientes or PacienteRepository()
        self.prontuarios = prontuarios or ProntuarioRepository()

    def _get(self, paciente_id: int) -> Paciente:
        paciente = self.pacientes.get_with_prontuario(paciente_id)
        if paciente is None:
            raise NotFoundError("Paciente não encontrado.")
        return paciente

    @staticmethod
    def _check_cpf_rules(cpf: str | None) -> None:
        if cpf and current_app.config["CPF_STRICT_VALIDATION"] and not is_valid_cpf(cpf):
            raise field_error("cpf", "CPF inválido.")

    def _ensure_cpf_available(self, cpf: str | None, ignore_id: int | None = None) -> None:
        if not cpf:
            return
        other = self.pacientes.get_by_cpf(cpf)
        if other is not None and other.id != ignore_id:
            raise ConflictError("CPF já cadastrado no sistema.")

    # --- CRUD -------------------------------------------------------------------
    def search(self, query: PacienteListQuery) -> list[Paciente]:
        cpf = only_digits(query.cpf) if query.cpf else None
        return self.pacientes.search(busca=query.busca, cpf=cpf)

    def get(self, paciente_id: int) -> Paciente:
        return self._get(paciente_id)

    def create(self, data: PacienteCreate) -> dict:
        self._check_cpf_rules(data.cpf)
        _check_sexo(data.sexo)
        self._ensure_cpf_available(data.cpf)

        paciente = Paciente(**data.model_dump())
        # Regra de negócio: todo paciente nasce com o prontuário 1:1 (mesma transação).
        paciente.prontuario = Prontuario()
        self.pacientes.add(paciente)
        database.commit("CPF já cadastrado no sistema.")
        return {
            "paciente_id": paciente.id,
            "prontuario_id": paciente.prontuario.id,
            "nome_completo": paciente.nome_completo,
        }

    def update(self, paciente_id: int, data: PacienteUpdate) -> Paciente:
        paciente = self._get(paciente_id)
        changes = data.model_dump(exclude_unset=True)
        if "cpf" in changes:
            self._check_cpf_rules(changes["cpf"])
            self._ensure_cpf_available(changes["cpf"], ignore_id=paciente.id)
        if "sexo" in changes:
            _check_sexo(changes["sexo"], paciente.sexo)
        apply_changes(paciente, changes, non_nullable=("nome_completo",))
        database.commit("CPF já cadastrado no sistema.")
        return paciente

    def delete(self, paciente_id: int) -> None:
        paciente = self._get(paciente_id)
        if paciente.prontuario is not None and paciente.prontuario.atendimentos:
            raise ConflictError(
                "O paciente possui atendimentos registrados e não pode ser excluído "
                "(o histórico clínico precisa ser preservado)."
            )
        self.pacientes.delete(paciente)
        database.commit("O paciente possui registros vinculados e não pode ser excluído.")

    # --- Visão clínica agregada -------------------------------------------------
    def get_prontuario(self, user: Usuario, paciente_id: int) -> SimpleNamespace:
        prontuario = self.prontuarios.get_by_paciente(paciente_id)
        if prontuario is None:
            raise NotFoundError("Prontuário não encontrado.")
        return SimpleNamespace(  # sem mexer no objeto do banco
            id=prontuario.id,
            paciente_id=prontuario.paciente_id,
            criado_em=prontuario.criado_em,
            paciente=prontuario.paciente,
            condicoes_medicas=prontuario.condicoes_medicas,
            alergias=prontuario.alergias,
            medicamentos=prontuario.medicamentos,
            atendimentos=access.visible_atendimentos(user, prontuario.atendimentos),
            relatos=self._relatos(user, prontuario),
        )

    @staticmethod
    def _relatos(user: Usuario, prontuario: Prontuario) -> list[dict]:
        relatos = []
        for atendimento in prontuario.atendimentos:
            for ficha in atendimento.fichas:
                texto = (ficha.semiologia.medicamentos_alergias or "").strip() if ficha.semiologia else ""
                if texto and access.ficha_readable(user, ficha):
                    relatos.append({
                        "ficha_id": ficha.id,
                        "status": ficha.status,
                        "aluno_nome": atendimento.aluno.nome if atendimento.aluno else None,
                        "data": ficha.aprovada_em or ficha.enviada_em or ficha.criada_em,
                        "texto": texto,
                    })
        return sorted(relatos, key=lambda r: (r["data"], r["ficha_id"]), reverse=True)
