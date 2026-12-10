from flask import Blueprint

from app.api.helpers import responds, validate
from app.schemas.odontograma import (
    HistoricoOdontogramaOut, OdontogramaOut, RegistroCreate, RegistroOut, RegistroRemocao, RegistroSubstituir,
    RegistroUpdate,
)
from app.security import permissions
from app.security.auth import auth_required, current_user
from app.services.odontograma import OdontogramaService

bp = Blueprint("odontograma", __name__)
service = OdontogramaService()


@bp.get("/prontuarios/<int:prontuario_id>/odontograma")
@auth_required(*permissions.CLINICAL)
@responds(OdontogramaOut)
def obter(prontuario_id: int):
    """Odontograma do prontuário com todas as marcações (vazio se ainda não houver)."""
    return service.get_by_prontuario(current_user(), prontuario_id)


@bp.get("/prontuarios/<int:prontuario_id>/odontograma/historico")
@auth_required(*permissions.CLINICAL)
@responds(HistoricoOdontogramaOut)
def historico(prontuario_id: int):
    """Quem criou, editou ou excluiu cada marca, do mais antigo para o mais novo."""
    return service.historico(current_user(), prontuario_id)


@bp.get("/atendimentos/<int:atendimento_id>/odontograma/registros")
@auth_required(*permissions.CLINICAL)
@responds(RegistroOut, many=True)
def listar(atendimento_id: int):
    """Marcações feitas neste atendimento."""
    return service.list_registros(current_user(), atendimento_id)


@bp.post("/atendimentos/<int:atendimento_id>/odontograma/registros")
@auth_required(*permissions.ALUNO)
@validate(body=RegistroCreate)
@responds(RegistroOut, status=201)
def registrar(atendimento_id: int, body: RegistroCreate):
    """Registra condição por dente (FDI) e face. ALUNO responsável."""
    return service.add_registro(current_user(), atendimento_id, body)


@bp.put("/atendimentos/<int:atendimento_id>/odontograma/registros/<int:registro_id>")
@auth_required(*permissions.ALUNO)
@validate(body=RegistroUpdate)
@responds(RegistroOut)
def atualizar(atendimento_id: int, registro_id: int, body: RegistroUpdate):
    """Corrige uma marcação. ALUNO responsável."""
    return service.update_registro(current_user(), atendimento_id, registro_id, body)


@bp.delete("/atendimentos/<int:atendimento_id>/odontograma/registros/<int:registro_id>")
@auth_required(*permissions.ALUNO)
@responds(status=204)
def excluir(atendimento_id: int, registro_id: int):
    """Remove uma marcação. ALUNO responsável."""
    service.delete_registro(current_user(), atendimento_id, registro_id)


@bp.post("/atendimentos/<int:atendimento_id>/odontograma/registros/<int:registro_id>/substituir")
@auth_required(*permissions.ALUNO)
@validate(body=RegistroSubstituir)
@responds(RegistroOut, status=201)
def substituir(atendimento_id: int, registro_id: int, body: RegistroSubstituir):
    """Altera uma condição já aprovada: cria um registro novo neste atendimento, com motivo."""
    return service.substituir(current_user(), atendimento_id, registro_id, body)


@bp.post("/atendimentos/<int:atendimento_id>/odontograma/registros/<int:registro_id>/remover")
@auth_required(*permissions.ALUNO)
@validate(body=RegistroRemocao)
@responds(RegistroOut, status=201)
def pedir_remocao(atendimento_id: int, registro_id: int, body: RegistroRemocao):
    """Pede a remoção de uma condição já aprovada (vale quando a ficha for aprovada)."""
    return service.pedir_remocao(current_user(), atendimento_id, registro_id, body)
