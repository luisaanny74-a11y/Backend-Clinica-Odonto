from flask import Blueprint

from app.api.helpers import responds
from app.schemas.dashboard import DashboardCoordenacaoOut
from app.security import permissions
from app.security.auth import auth_required
from app.services.dashboard import DashboardService

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")
service = DashboardService()


@bp.get("/coordenacao")
@auth_required(*permissions.ADMIN)
@responds(DashboardCoordenacaoOut)
def coordenacao():
    """Indicadores por Aluno (atendimentos e fichas) e por Professor (avaliações). ADMIN (Coordenação)."""
    return service.coordenacao()
