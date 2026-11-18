from flask import Blueprint

from app.api.helpers import responds, validate
from app.schemas.especialidade import EspecialidadeCreate, EspecialidadeOut, EspecialidadeUpdate
from app.security import permissions
from app.security.auth import auth_required
from app.services.especialidades import EspecialidadeService

bp = Blueprint("especialidades", __name__, url_prefix="/especialidades")
service = EspecialidadeService()


@bp.get("")
@auth_required()
@responds(EspecialidadeOut, many=True)
def listar():
    """Catálogo de especialidades."""
    return service.list()


@bp.post("")
@auth_required(*permissions.ADMIN)
@validate(body=EspecialidadeCreate)
@responds(EspecialidadeOut, status=201)
def criar(body: EspecialidadeCreate):
    """Cria uma especialidade. ADMIN."""
    return service.create(body)


@bp.get("/<int:especialidade_id>")
@auth_required()
@responds(EspecialidadeOut)
def obter(especialidade_id: int):
    """Consulta uma especialidade."""
    return service.get(especialidade_id)


@bp.put("/<int:especialidade_id>")
@auth_required(*permissions.ADMIN)
@validate(body=EspecialidadeUpdate)
@responds(EspecialidadeOut)
def atualizar(especialidade_id: int, body: EspecialidadeUpdate):
    """Atualiza nome/ativo da especialidade. ADMIN."""
    return service.update(especialidade_id, body)


@bp.delete("/<int:especialidade_id>")
@auth_required(*permissions.ADMIN)
@responds(status=204)
def excluir(especialidade_id: int):
    """Exclui especialidade nunca utilizada (em uso: 409, inative-a). ADMIN."""
    service.delete(especialidade_id)
