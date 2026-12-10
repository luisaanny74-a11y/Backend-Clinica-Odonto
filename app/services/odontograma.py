from __future__ import annotations

from app import database
from app.errors import BadRequestError, ConflictError, NotFoundError
from app.models import (
    AcaoEventoOdontograma, Odontograma, OdontogramaEvento, OdontogramaRegistro, TipoRegistroOdontograma, Usuario,
)
from app.repositories.odontograma import (
    CondicaoOdontologicaRepository,
    EventoOdontogramaRepository,
    OdontogramaRepository,
    RegistroOdontogramaRepository,
)
from app.repositories.pacientes import ProntuarioRepository
from app.schemas.odontograma import RegistroCreate, RegistroOut, RegistroRemocao, RegistroSubstituir, RegistroUpdate
from app.services import access
from app.services._utils import apply_changes, field_error


def _snapshot(registro: OdontogramaRegistro) -> dict:
    """Cópia da marca para o histórico (a marca pode ser apagada depois)."""
    return {
        "numero_dente": registro.numero_dente,
        "face": registro.face.value if hasattr(registro.face, "value") else registro.face,
        "condicao_id": registro.condicao_id,
        "observacao": registro.observacao,
    }


class OdontogramaService:
    """O odontograma pertence ao prontuário; cada marcação nasce de um atendimento."""

    def __init__(self, odontogramas=None, registros=None, condicoes=None, prontuarios=None, eventos=None):
        self.eventos = eventos or EventoOdontogramaRepository()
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
        if access.is_reviewer(user):  # sem as marcações de rascunhos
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

    def historico(self, user: Usuario, prontuario_id: int) -> dict:
        """Eventos do mais antigo para o mais novo, com o mesmo filtro do odontograma do prontuário."""
        if self.prontuarios.get(prontuario_id) is None:
            raise NotFoundError("Prontuário não encontrado.")
        odontograma = self.odontogramas.get_by_prontuario(prontuario_id)
        if odontograma is None:
            return {"eventos": []}
        eventos = self.eventos.list_by_odontograma(odontograma.id)
        if access.is_reviewer(user):  # sem os eventos de rascunhos
            visiveis = self.registros.situacoes(prontuario_id)
            eventos = [e for e in eventos if e.atendimento_id in visiveis]
        return {"eventos": eventos}

    def _evento(self, odontograma_id: int, registro_id: int, atendimento_id: int, usuario: Usuario,
                acao: AcaoEventoOdontograma, antes: dict | None, depois: dict | None) -> None:
        self.eventos.add(
            OdontogramaEvento(
                odontograma_id=odontograma_id, registro_id=registro_id, atendimento_id=atendimento_id,
                usuario_id=usuario.id, acao=acao, antes=antes, depois=depois,
            )
        )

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
        database.flush()
        self._evento(odontograma.id, registro.id, atendimento.id, aluno, AcaoEventoOdontograma.CRIADA,
                     None, _snapshot(registro))
        database.commit()
        return registro

    def update_registro(self, aluno: Usuario, atendimento_id: int, registro_id: int,
                        data: RegistroUpdate) -> OdontogramaRegistro:
        access.get_atendimento_for_records(aluno, atendimento_id, "Não autorizado.")
        registro = self._get_registro(atendimento_id, registro_id)
        if registro.tipo == TipoRegistroOdontograma.REMOCAO:
            raise ConflictError("Um pedido de remoção não pode ser editado. Desfaça-o e peça de novo.")
        changes = data.model_dump(exclude_unset=True)
        if registro.substitui_id is not None and changes.get("numero_dente") not in (None, registro.numero_dente):
            raise field_error("numero_dente", "O dente é sempre o da condição aprovada.")
        if changes.get("condicao_id") is not None:
            self._require_condicao(changes["condicao_id"])
        antes = _snapshot(registro)
        apply_changes(registro, changes, non_nullable=("numero_dente", "face", "condicao_id"))
        depois = _snapshot(registro)
        if depois != antes:
            self._evento(registro.odontograma_id, registro.id, atendimento_id, aluno,
                         AcaoEventoOdontograma.EDITADA, antes, depois)
        database.commit()
        return registro

    def delete_registro(self, aluno: Usuario, atendimento_id: int, registro_id: int) -> None:
        access.get_atendimento_for_records(aluno, atendimento_id, "Não autorizado.")
        registro = self._get_registro(atendimento_id, registro_id)
        self._evento(registro.odontograma_id, registro.id, atendimento_id, aluno,
                     AcaoEventoOdontograma.EXCLUIDA, _snapshot(registro), None)
        self.registros.delete(registro)
        database.commit()

    # --- mudar uma condição já aprovada ---------------------------------------------------------
    def _origem(self, atendimento, registro_id: int) -> OdontogramaRegistro:
        """A marca aprovada que será alterada ou removida, com as regras do contrato (9.1)."""
        origem = self.registros.get_do_prontuario(atendimento.prontuario_id, registro_id)
        if origem is None:
            raise NotFoundError("Condição aprovada não encontrada neste prontuário.")
        situacoes = self.registros.situacoes(atendimento.prontuario_id)
        if origem.atendimento_id == atendimento.id:
            raise ConflictError("Esta marca é deste atendimento: edite ou exclua a marca.")
        if origem.tipo != TipoRegistroOdontograma.MARCA or situacoes.get(origem.atendimento_id) != "APROVADA":
            raise ConflictError("Só uma condição já aprovada pode ser alterada ou removida assim.")
        for mudanca in self.registros.mudancas_de(origem.id):
            if situacoes.get(mudanca.atendimento_id) == "APROVADA":
                raise ConflictError("Esta condição já foi alterada ou removida.")
            raise ConflictError("Já existe uma mudança pendente para esta condição.")
        return origem

    def _registrar_mudanca(self, aluno: Usuario, atendimento, origem: OdontogramaRegistro, *, tipo,
                           face, condicao_id, observacao, motivo: str) -> OdontogramaRegistro:
        registro = self.registros.add(
            OdontogramaRegistro(
                odontograma_id=origem.odontograma_id, atendimento_id=atendimento.id, registrado_por=aluno.id,
                numero_dente=origem.numero_dente, face=face, condicao_id=condicao_id, observacao=observacao,
                tipo=tipo, substitui_id=origem.id, motivo=motivo,
            )
        )
        database.flush()
        self._evento(origem.odontograma_id, registro.id, atendimento.id, aluno, AcaoEventoOdontograma.CRIADA,
                     None, _snapshot(registro))
        database.commit()
        return registro

    def substituir(self, aluno: Usuario, atendimento_id: int, registro_id: int,
                   data: RegistroSubstituir) -> OdontogramaRegistro:
        atendimento = access.get_atendimento_for_records(aluno, atendimento_id, "Não autorizado.")
        origem = self._origem(atendimento, registro_id)
        face = data.face or origem.face
        condicao_id = data.condicao_id or origem.condicao_id
        observacao = data.observacao if "observacao" in data.model_fields_set else origem.observacao
        if (face, condicao_id, observacao or None) == (origem.face, origem.condicao_id, origem.observacao or None):
            raise field_error("condicao_id", "Nada mudou em relação à condição aprovada.")
        self._require_condicao(condicao_id)
        return self._registrar_mudanca(
            aluno, atendimento, origem, tipo=TipoRegistroOdontograma.MARCA, face=face,
            condicao_id=condicao_id, observacao=observacao, motivo=data.motivo,
        )

    def pedir_remocao(self, aluno: Usuario, atendimento_id: int, registro_id: int,
                      data: RegistroRemocao) -> OdontogramaRegistro:
        atendimento = access.get_atendimento_for_records(aluno, atendimento_id, "Não autorizado.")
        origem = self._origem(atendimento, registro_id)
        return self._registrar_mudanca(
            aluno, atendimento, origem, tipo=TipoRegistroOdontograma.REMOCAO, face=origem.face,
            condicao_id=origem.condicao_id, observacao=origem.observacao, motivo=data.motivo,
        )


class CatalogoOdontologicoService:
    def __init__(self, condicoes=None):
        self.condicoes = condicoes or CondicaoOdontologicaRepository()

    def list(self):
        return self.condicoes.list_all()
