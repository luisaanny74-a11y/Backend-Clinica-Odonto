from __future__ import annotations

from io import BytesIO

from flask import Blueprint, jsonify, request, send_file
from pydantic import ValidationError

from app.api.helpers import responds, validate
from app.errors import unprocessable_from
from app.schemas.documento import DocumentoCreate, DocumentoOut, DocumentoRemocao, DocumentosOut
from app.security import permissions
from app.security.auth import auth_required, current_user
from app.services.documentos import DocumentoService

bp = Blueprint("documentos", __name__)
service = DocumentoService()


@bp.get("/prontuarios/<int:prontuario_id>/documentos")
@auth_required(*permissions.CLINICAL)
@responds(DocumentosOut)
def listar(prontuario_id: int):
    """Documentos e exames do prontuário (sem os removidos), do mais novo para o mais antigo."""
    return {"documentos": service.list(current_user(), prontuario_id)}


@bp.post("/prontuarios/<int:prontuario_id>/documentos")
@auth_required(*permissions.CLINICAL)
def enviar(prontuario_id: int):
    """Anexa um PDF, JPG, PNG ou Word (.docx) de até 5 MB. Corpo multipart: `arquivo` + campos de texto."""
    campos = {k: v for k, v in request.form.items() if v != ""}
    try:
        data = DocumentoCreate.model_validate(campos)
    except ValidationError as exc:
        raise unprocessable_from(exc) from exc
    documento = service.create(current_user(), prontuario_id, data, request.files.get("arquivo"))
    payload = DocumentoOut.model_validate(documento, from_attributes=True).model_dump(mode="json")
    return jsonify(payload), 201


@bp.get("/documentos/<int:documento_id>/arquivo")
@auth_required(*permissions.CLINICAL)
def baixar(documento_id: int):
    """Baixa o arquivo original."""
    documento = service.download(current_user(), documento_id)
    resposta = send_file(
        BytesIO(documento.conteudo), mimetype=documento.mime_type, as_attachment=True,
        download_name=documento.nome_arquivo,
    )
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["Cache-Control"] = "private, no-store"
    return resposta


@bp.delete("/documentos/<int:documento_id>")
@auth_required(*permissions.CLINICAL)
@validate(body=DocumentoRemocao)
@responds(status=204)
def remover(documento_id: int, body: DocumentoRemocao):
    """Remove da lista (o registro fica guardado). Exige o motivo."""
    service.remove(current_user(), documento_id, body)
