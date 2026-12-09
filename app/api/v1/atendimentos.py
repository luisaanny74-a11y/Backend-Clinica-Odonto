from flask import Blueprint

from app.api.helpers import responds, validate
from app.schemas.atendimento import (
    AtendimentoCreate,
    AtendimentoOut,
    AtendimentosQuery,
    AtendimentoUpdate,
    MeusAtendimentosQuery,
    SinaisVitaisIn,
    SinaisVitaisOut,
)
from app.security import permissions
from app.security.auth import auth_required, current_user
from app.services.atendimentos import AtendimentoService, SinaisVitaisService

bp = Blueprint("atendimentos", __name__, url_prefix="/atendimentos")
atendimentos = AtendimentoService()
sinais = SinaisVitaisService()


@bp.post("")
@auth_required(*permissions.ALUNO)
@validate(body=AtendimentoCreate)
@responds(AtendimentoOut, status=201)
def criar(body: AtendimentoCreate):
    """Inicia um atendimento. O aluno responsável é o dono do token. ALUNO."""
    return atendimentos.create(current_user(), body)


@bp.get("")
@auth_required(*permissions.REVIEWERS, *permissions.ADMIN)
@validate(query=AtendimentosQuery)
@responds(AtendimentoOut, many=True)
def listar(query: AtendimentosQuery):
    """Lista atendimentos (filtros: status da ficha, prontuario_id, aluno_id). PROFESSOR/RESPONSAVEL_TECNICA (sem rascunhos)/ADMIN."""
    return atendimentos.list(current_user(), query)


@bp.get("/meus")
@auth_required(*permissions.ALUNO)
@validate(query=MeusAtendimentosQuery)
@responds(AtendimentoOut, many=True)
def meus(query: MeusAtendimentosQuery):
    """Atendimentos do aluno autenticado (?status=CORRECAO_SOLICITADA filtra pela ficha). ALUNO."""
    return atendimentos.list_mine(current_user(), query)


@bp.get("/<int:atendimento_id>")
@auth_required(*permissions.CLINICAL)
@responds(AtendimentoOut)
def obter(atendimento_id: int):
    """Consulta um atendimento (aluno: só os seus)."""
    return atendimentos.get(current_user(), atendimento_id)


@bp.put("/<int:atendimento_id>")
@auth_required(*permissions.ALUNO)
@validate(body=AtendimentoUpdate)
@responds(AtendimentoOut)
def atualizar(atendimento_id: int, body: AtendimentoUpdate):
    """Altera a especialidade de um atendimento em aberto. ALUNO responsável."""
    return atendimentos.update(current_user(), atendimento_id, body)


@bp.patch("/<int:atendimento_id>/finalizar")
@auth_required(*permissions.ALUNO)
@responds(AtendimentoOut)
def finalizar(atendimento_id: int):
    """Finaliza o atendimento (passa a ser somente leitura). ALUNO responsável."""
    return atendimentos.finalize(current_user(), atendimento_id)


@bp.delete("/<int:atendimento_id>")
@auth_required(*permissions.ALUNO, *permissions.ADMIN)
@responds(status=204)
def excluir(atendimento_id: int):
    """Exclui atendimento sem fichas (com fichas: 409). ALUNO responsável ou ADMIN."""
    atendimentos.delete(current_user(), atendimento_id)


# --- Sinais vitais (pertencem ao atendimento) ------------------------------------------
@bp.post("/<int:atendimento_id>/sinais-vitais")
@auth_required(*permissions.ALUNO)
@validate(body=SinaisVitaisIn)
@responds(SinaisVitaisOut, status=201)
def registrar_sinais(atendimento_id: int, body: SinaisVitaisIn):
    """Registra sinais vitais. ALUNO responsável."""
    return sinais.create(current_user(), atendimento_id, body)


@bp.get("/<int:atendimento_id>/sinais-vitais")
@auth_required(*permissions.CLINICAL)
@responds(SinaisVitaisOut, many=True)
def listar_sinais(atendimento_id: int):
    """Lista os registros de sinais vitais do atendimento."""
    return sinais.list(current_user(), atendimento_id)


@bp.get("/<int:atendimento_id>/sinais-vitais/<int:sinais_id>")
@auth_required(*permissions.CLINICAL)
@responds(SinaisVitaisOut)
def obter_sinais(atendimento_id: int, sinais_id: int):
    """Consulta um registro de sinais vitais."""
    return sinais.get(current_user(), atendimento_id, sinais_id)


@bp.put("/<int:atendimento_id>/sinais-vitais/<int:sinais_id>")
@auth_required(*permissions.ALUNO)
@validate(body=SinaisVitaisIn)
@responds(SinaisVitaisOut)
def atualizar_sinais(atendimento_id: int, sinais_id: int, body: SinaisVitaisIn):
    """Corrige um registro de sinais vitais. ALUNO responsável."""
    return sinais.update(current_user(), atendimento_id, sinais_id, body)


@bp.delete("/<int:atendimento_id>/sinais-vitais/<int:sinais_id>")
@auth_required(*permissions.ALUNO)
@responds(status=204)
def excluir_sinais(atendimento_id: int, sinais_id: int):
    """Remove um registro de sinais vitais. ALUNO responsável."""
    sinais.delete(current_user(), atendimento_id, sinais_id)
