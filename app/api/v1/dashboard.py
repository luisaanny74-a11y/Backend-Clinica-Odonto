from flask import Blueprint

from app.api.helpers import responds, validate
from app.schemas.dashboard import DashboardCoordenacaoOut, DashboardQuery
from app.security import permissions
from app.security.auth import auth_required
from app.services.dashboard import DashboardService

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")
service = DashboardService()


@bp.get("/coordenacao")
@auth_required(*permissions.ADMIN)
@validate(query=DashboardQuery)
@responds(DashboardCoordenacaoOut)
def coordenacao(query: DashboardQuery):
    """Indicadores por Aluno (atendimentos e fichas) e por Professor (avaliações), com filtro opcional `desde`. ADMIN (Coordenação)."""
    return service.coordenacao(query.desde)
