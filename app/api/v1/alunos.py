from flask import Blueprint

from app.api.helpers import responds, validate
from app.schemas.usuario import AlunoSimplesOut, AlunosQuery
from app.security import permissions
from app.security.auth import auth_required
from app.services.usuarios import UsuarioService

bp = Blueprint("alunos", __name__, url_prefix="/alunos")
service = UsuarioService()


@bp.get("")
@auth_required(*permissions.REVIEWERS, *permissions.ADMIN)
@validate(query=AlunosQuery)
@responds(AlunoSimplesOut, many=True)
def listar(query: AlunosQuery):
    """Alunos ativos (?ativo=true). PROFESSOR/RESPONSAVEL_TECNICA/ADMIN."""
    return service.list_active_students()
