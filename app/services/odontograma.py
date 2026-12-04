from __future__ import annotations

from app import database
from app.errors import BadRequestError, NotFoundError
from app.models import Odontograma, OdontogramaRegistro, PerfilUsuario, Usuario
from app.repositories.odontograma import (
    CondicaoOdontologicaRepository,
    OdontogramaRepository,
    RegistroOdontogramaRepository,
)
from app.repositories.pacientes import ProntuarioRepository
from app.schemas.odontograma import RegistroCreate, RegistroOut, RegistroUpdate
from app.services import access
from app.services._utils import apply_changes


class OdontogramaService:
    """O odontograma pertence ao prontuário; cada marcação nasce de um atendimento."""

    def __init__(self, odontogramas=None, registros=None, condicoes=None, prontuarios=None):
        self.odontogramas = odontogramas or OdontogramaRepository()
        self.registros = registros or RegistroOdontogramaRepository()
        self.condicoes = condicoes or CondicaoOdontologicaRepository()
        self.prontuarios = prontuarios or ProntuarioRepository()

    def _require_condicao(self, condicao_id: int) -> None:
        condicao = self.condicoes.get(condicao_id)
        if condicao is None:
            raise NotFoundError("Condição odontológica não encontrada.")
        if not condicao.ativo:
            raise BadRequestError("A condição odontológica informada está inativa.")

    def _get_registro(self, atendimento_id: int, registro_id: int) -> OdontogramaRegistro:
        registro = self.registros.get_of_atendimento(atendimento_id, registro_id)
        if registro is None:
            raise NotFoundError("Registro de odontograma não encontrado.")
        return registro

    # --- consulta ---------------------------------------------------------------------
    def get_by_prontuario(self, user: Usuario, prontuario_id: int) -> dict:
        if self.prontuarios.get(prontuario_id) is None:
            raise NotFoundError("Prontuário não encontrado.")
        odontograma = self.odontogramas.get_by_prontuario(prontuario_id)
        if odontograma is None:  # ainda sem marcações: estrutura vazia, não erro
            return {"id": None, "prontuario_id": prontuario_id, "criado_em": None, "registros": []}
        situacoes = self.registros.situacoes(prontuario_id)
        registros = odontograma.registros
        if user.perfil == PerfilUsuario.PROFESSOR:  # sem as marcações de rascunhos
            registros = [r for r in registros if r.atendimento_id in situacoes]
        return {
            "id": odontograma.id,
            "prontuario_id": odontograma.prontuario_id,
            "criado_em": odontograma.criado_em,
            "registros": [
                {
                    **RegistroOut.model_validate(r).model_dump(),
                    "situacao": situacoes.get(r.atendimento_id, "RASCUNHO"),
                }
                for r in registros
            ],
        }

    def list_registros(self, user: Usuario, atendimento_id: int) -> list[OdontogramaRegistro]:
        access.ensure_can_view(user, access.get_atendimento(atendimento_id))
        return self.registros.list_by_atendimento(atendimento_id)

    # --- escrita (aluno responsável) ----------------------------------------------------------
    def add_registro(self, aluno: Usuario, atendimento_id: int, data: RegistroCreate) -> OdontogramaRegistro:
        atendimento = access.get_atendimento_for_records(aluno, atendimento_id, "Não autorizado.")
        self._require_condicao(data.condicao_id)

        odontograma = self.odontogramas.get_by_prontuario(atendimento.prontuario_id)
        if odontograma is None:
            odontograma = self.odontogramas.add(Odontograma(prontuario_id=atendimento.prontuario_id))
            database.flush()

        registro = self.registros.add(
            OdontogramaRegistro(
                odontograma_id=odontograma.id,
                atendimento_id=atendimento.id,
                registrado_por=aluno.id,
                **data.model_dump(),
            )
        )
        database.commit()
        return registro

    def update_registro(self, aluno: Usuario, atendimento_id: int, registro_id: int,
                        data: RegistroUpdate) -> OdontogramaRegistro:
        access.get_atendimento_for_records(aluno, atendimento_id, "Não autorizado.")
        registro = self._get_registro(atendimento_id, registro_id)
        changes = data.model_dump(exclude_unset=True)
        if changes.get("condicao_id") is not None:
            self._require_condicao(changes["condicao_id"])
        apply_changes(registro, changes, non_nullable=("numero_dente", "face", "condicao_id"))
        database.commit()
        return registro

    def delete_registro(self, aluno: Usuario, atendimento_id: int, registro_id: int) -> None:
        access.get_atendimento_for_records(aluno, atendimento_id, "Não autorizado.")
        self.registros.delete(self._get_registro(atendimento_id, registro_id))
        database.commit()


class CatalogoOdontologicoService:
    def __init__(self, condicoes=None):
        self.condicoes = condicoes or CondicaoOdontologicaRepository()

    def list(self):
        return self.condicoes.list_all()
