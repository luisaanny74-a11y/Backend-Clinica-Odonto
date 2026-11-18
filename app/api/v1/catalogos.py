from flask import Blueprint

from app.api.helpers import responds
from app.schemas.clinico import CondicaoMedicaOut
from app.schemas.odontograma import CondicaoOdontologicaOut
from app.security.auth import auth_required
from app.services.clinico import CatalogoCondicoesMedicasService
from app.services.odontograma import CatalogoOdontologicoService

bp = Blueprint("catalogos", __name__)
medicas = CatalogoCondicoesMedicasService()
odontologicas = CatalogoOdontologicoService()


@bp.get("/condicoes-medicas")
@auth_required()
@responds(CondicaoMedicaOut, many=True)
def condicoes_medicas():
    """Catálogo de condições médicas (use o `id` em POST /pacientes/{id}/condicoes-medicas)."""
    return medicas.list()


@bp.get("/condicoes-odontologicas")
@auth_required()
@responds(CondicaoOdontologicaOut, many=True)
def condicoes_odontologicas():
    """Catálogo de condições odontológicas (use o `id` nas marcações do odontograma)."""
    return odontologicas.list()
