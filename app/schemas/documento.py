from __future__ import annotations

from datetime import date, datetime
from typing import Annotated

from pydantic import StringConstraints

from app.models.enums import TipoDocumento
from app.schemas.common import InputSchema, OptStr, OutputSchema


class DocumentoCreate(InputSchema):
    """Campos de texto do formulário multipart (o arquivo vai no campo `arquivo`)."""

    tipo: TipoDocumento
    titulo: Annotated[str, StringConstraints(min_length=2, max_length=150)]
    data_documento: date | None = None
    assinado_por: Annotated[str, StringConstraints(max_length=150)] | None = None
    atendimento_id: int | None = None
    observacao: OptStr = None


class DocumentoRemocao(InputSchema):
    motivo: Annotated[str, StringConstraints(min_length=10, max_length=500)]


class DocumentoOut(OutputSchema):
    id: int
    prontuario_id: int
    tipo: TipoDocumento
    titulo: str
    nome_arquivo: str
    mime_type: str
    tamanho: int
    data_documento: date | None = None
    assinado_por: str | None = None
    atendimento_id: int | None = None
    observacao: str | None = None
    enviado_por: str | None = None
    enviado_por_id: int
    enviado_em: datetime


class DocumentosOut(OutputSchema):
    documentos: list[DocumentoOut]
