from flask import Blueprint

from app.api.helpers import responds, validate
from app.schemas.ficha import (
    AprovacaoCreate,
    AprovacaoOut,
    DecisaoOut,
    FichaCreateOut,
    FichaOut,
    FichasQuery,
    FichaSubmitOut,
    HistoricoStatusOut,
    SemiologiaUpdate,
)
from app.security import permissions
from app.security.auth import auth_required, current_user
from app.services.fichas import FichaService

bp = Blueprint("fichas", __name__)
service = FichaService()


@bp.post("/atendimentos/<int:atendimento_id>/fichas/semiologia")
@auth_required(*permissions.ALUNO)
@responds(FichaCreateOut, status=201)
def criar_semiologia(atendimento_id: int):
    """Cria a ficha de Semiologia (status inicial RASCUNHO). ALUNO responsável."""
    return service.create_semiologia(current_user(), atendimento_id)


@bp.get("/fichas")
@auth_required(*permissions.PROFESSOR)
@validate(query=FichasQuery)
@responds(FichaOut, many=True)
def listar(query: FichasQuery):
    """Lista fichas para revisão (?status=AGUARDANDO_APROVACAO). PROFESSOR."""
    return service.list(current_user(), query)


@bp.get("/fichas/<int:ficha_id>")
@auth_required(*permissions.CLINICAL)
@responds(FichaOut)
def obter(ficha_id: int):
    """Consulta a ficha (aluno: as suas e as aprovadas; professor: as enviadas; admin: todas)."""
    return service.get(current_user(), ficha_id)


@bp.patch("/fichas/<int:ficha_id>")
@auth_required(*permissions.ALUNO)
@validate(body=SemiologiaUpdate)
@responds(FichaOut)
def salvar_rascunho(ficha_id: int, body: SemiologiaUpdate):
    """Salva rascunho/correção (RASCUNHO ou CORRECAO_SOLICITADA). ALUNO responsável."""
    return service.save_draft(current_user(), ficha_id, body)


@bp.patch("/fichas/<int:ficha_id>/submeter")
@auth_required(*permissions.ALUNO)
@responds(FichaSubmitOut)
def submeter(ficha_id: int):
    """Envia (ou reenvia após correção) a ficha para aprovação. ALUNO responsável."""
    return service.submit(current_user(), ficha_id)


@bp.delete("/fichas/<int:ficha_id>")
@auth_required(*permissions.ALUNO)
@responds(status=204)
def excluir(ficha_id: int):
    """Exclui uma ficha ainda em RASCUNHO. ALUNO responsável."""
    service.delete(current_user(), ficha_id)


@bp.post("/fichas/<int:ficha_id>/aprovacoes")
@auth_required(*permissions.PROFESSOR)
@validate(body=AprovacaoCreate)
@responds(DecisaoOut)
def registrar_decisao(ficha_id: int, body: AprovacaoCreate):
    """Aprova ou solicita correção (observação obrigatória na correção). PROFESSOR."""
    novo = service.decide(current_user(), ficha_id, body)
    return {"message": "Decisão registrada com sucesso.", "novo_status": novo}


@bp.get("/fichas/<int:ficha_id>/aprovacoes")
@auth_required(*permissions.CLINICAL)
@responds(AprovacaoOut, many=True)
def listar_aprovacoes(ficha_id: int):
    """Decisões do professor sobre a ficha (aluno: só nas suas)."""
    return service.list_aprovacoes(current_user(), ficha_id)


@bp.get("/fichas/<int:ficha_id>/historico")
@auth_required(*permissions.CLINICAL)
@responds(HistoricoStatusOut, many=True)
def historico(ficha_id: int):
    """Rastreabilidade das mudanças de status da ficha (aluno: só nas suas)."""
    return service.list_historico(current_user(), ficha_id)
