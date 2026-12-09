"""Confere o arquivo enviado pelo conteúdo (não pelo nome nem pelo cabeçalho do cliente)."""
from __future__ import annotations

import io
import re
import unicodedata
import zipfile

from app.errors import UnsupportedMediaTypeError

MSG_FORMATO = "Formato não aceito. Envie PDF, JPG, PNG ou Word (.docx)."
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_MAX_DESCOMPRIMIDO = 100 * 1024 * 1024  # proteção contra "zip bomb"


def _is_docx(dados: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(dados)) as zf:
            nomes = zf.namelist()
            if "[Content_Types].xml" not in nomes or not any(n.startswith("word/") for n in nomes):
                return False
            if any(n.lower().endswith("vbaproject.bin") for n in nomes):  # macros
                return False
            return sum(info.file_size for info in zf.infolist()) <= _MAX_DESCOMPRIMIDO
    except (zipfile.BadZipFile, ValueError, OSError):
        return False


def detect_mime(dados: bytes) -> tuple[str, str]:
    """(mime, extensão) pelo conteúdo; levanta 415 se não for PDF, PNG, JPEG ou DOCX."""
    if dados.startswith(b"%PDF-"):
        return "application/pdf", ".pdf"
    if dados.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", ".png"
    if dados.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", ".jpg"
    if dados.startswith(b"PK") and _is_docx(dados):
        return DOCX_MIME, ".docx"
    raise UnsupportedMediaTypeError(MSG_FORMATO)


def safe_filename(nome: str | None, extensao: str) -> str:
    """Nome só com letras, números, ponto, hífen e sublinhado; a extensão vem do conteúdo."""
    base = (nome or "").replace("\\", "/").rsplit("/", 1)[-1]
    base = base.rsplit(".", 1)[0] if "." in base else base
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", base).strip("_")[:80] or "documento"
    return base + extensao
