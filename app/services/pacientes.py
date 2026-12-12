from __future__ import annotations

import hashlib
from types import SimpleNamespace

from flask import current_app

from app import database
from app.errors import ConflictError, NotFoundError, PayloadTooLargeError, UnsupportedMediaTypeError
from app.models import Paciente, PacienteFoto, PerfilUsuario, Prontuario, Usuario
from app.repositories.pacientes import PacienteRepository, ProntuarioRepository
from app.schemas.paciente import PacienteCreate, PacienteListQuery, PacienteUpdate
from app.services import access
from app.services._utils import apply_changes, field_error
from app.utils.files import detect_mime
from app.utils.time import utcnow
from app.utils.validators import is_valid_cpf, only_digits


SEXOS = ("Feminino", "Masculino")
PRONOMES = ("Ela/Dela", "Ele/Dele", "Elu/Delu", "Outro")


def _check_sexo(valor: str | None, atual: str | None = None) -> None:
    """Só os três valores; um valor antigo reenviado sem mudança não é recusado."""
    if valor and valor != atual and valor not in SEXOS:
        raise field_error("sexo", "Escolha Feminino ou Masculino.")


def _check_pronomes(dados: dict) -> None:
    """Pronomes: uma das opções; o complemento só vale (e só fica guardado) com "Outro"."""
    if dados.get("pronomes") and dados["pronomes"] not in PRONOMES:
        raise field_error("pronomes", "Escolha Ela/Dela, Ele/Dele, Elu/Delu ou Outro.")
    if "pronomes" in dados and dados["pronomes"] != "Outro":
        dados["pronomes_outro"] = None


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
        dados = data.model_dump()
        _check_pronomes(dados)
        self._ensure_cpf_available(data.cpf)

        paciente = Paciente(**dados)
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
        if "pronomes_outro" in changes and "pronomes" not in changes and paciente.pronomes != "Outro":
            changes.pop("pronomes_outro")
        _check_pronomes(changes)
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

    # --- Foto de perfil (câmera ou upload) --------------------------------------
    def get_foto(self, paciente_id: int) -> PacienteFoto:
        self._get(paciente_id)
        foto = self.pacientes.get_foto(paciente_id)
        if foto is None:
            raise NotFoundError("Este paciente ainda não tem foto.")
        return foto

    def set_foto(self, user: Usuario, paciente_id: int, arquivo) -> PacienteFoto:
        paciente = self._get(paciente_id)
        if arquivo is None or not arquivo.filename:
            raise field_error("arquivo", "Tire ou escolha a foto do paciente.")
        limite = current_app.config["PHOTO_MAX_BYTES"]
        dados = arquivo.read(limite + 1)
        if len(dados) > limite:
            raise PayloadTooLargeError(f"Foto grande demais. O limite é {limite // (1024 * 1024)} MB.")
        if not dados:
            raise field_error("arquivo", "O arquivo está vazio.")
        mime, _ = detect_mime(dados)
        if mime not in ("image/jpeg", "image/png"):
            raise UnsupportedMediaTypeError("Formato não aceito. Envie a foto em JPG ou PNG.")
        foto = self.pacientes.get_foto(paciente_id)
        if foto is None:
            foto = self.pacientes.add_foto(PacienteFoto(paciente_id=paciente.id, enviado_por_id=user.id))
        foto.mime_type, foto.tamanho, foto.conteudo = mime, len(dados), dados
        foto.sha256 = hashlib.sha256(dados).hexdigest()
        foto.enviado_por_id, foto.atualizada_em = user.id, utcnow()
        database.commit()
        return foto

    def remove_foto(self, paciente_id: int) -> None:
        foto = self.get_foto(paciente_id)
        self.pacientes.delete(foto)
        database.commit()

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
