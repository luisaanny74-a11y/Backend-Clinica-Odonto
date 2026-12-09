from __future__ import annotations

import hashlib

from flask import current_app

from app import database
from app.errors import ConflictError, ForbiddenError, NotFoundError, PayloadTooLargeError
from app.models import DocumentoProntuario, Ficha, PerfilUsuario, Usuario
from app.repositories.atendimentos import AtendimentoRepository
from app.repositories.documentos import DocumentoRepository
from app.repositories.pacientes import ProntuarioRepository
from app.schemas.documento import DocumentoCreate, DocumentoRemocao
from app.services import access
from app.services import ficha_workflow as workflow
from app.services._utils import field_error
from app.utils.files import detect_mime, safe_filename
from app.utils.time import utcnow

_GESTORES = (PerfilUsuario.ADMIN, PerfilUsuario.RESPONSAVEL_TECNICA)


class DocumentoService:
    def __init__(self, documentos=None, prontuarios=None, atendimentos=None):
        self.documentos = documentos or DocumentoRepository()
        self.prontuarios = prontuarios or ProntuarioRepository()
        self.atendimentos = atendimentos or AtendimentoRepository()

    # --- consulta -----------------------------------------------------------
    def _prontuario(self, prontuario_id: int):
        prontuario = self.prontuarios.get(prontuario_id)
        if prontuario is None:
            raise NotFoundError("Prontuário não encontrado.")
        return prontuario

    def _atendimentos_visiveis(self, user: Usuario, prontuario_id: int) -> set[int]:
        todos = self.atendimentos.list(prontuario_id=prontuario_id)
        return {item.id for item in access.visible_atendimentos(user, todos)}

    def _visivel(self, user: Usuario, documento: DocumentoProntuario, visiveis: set[int]) -> bool:
        return documento.atendimento_id is None or documento.atendimento_id in visiveis

    def list(self, user: Usuario, prontuario_id: int) -> list[DocumentoProntuario]:
        self._prontuario(prontuario_id)
        visiveis = self._atendimentos_visiveis(user, prontuario_id)
        return [d for d in self.documentos.list_by_prontuario(prontuario_id) if self._visivel(user, d, visiveis)]

    def _get_visivel(self, user: Usuario, documento_id: int, *, com_conteudo: bool = False) -> DocumentoProntuario:
        documento = (
            self.documentos.get_with_content(documento_id) if com_conteudo else self.documentos.get(documento_id)
        )
        if documento is None or documento.removido_em is not None:
            raise NotFoundError("Documento não encontrado.")
        if not self._visivel(user, documento, self._atendimentos_visiveis(user, documento.prontuario_id)):
            raise NotFoundError("Documento não encontrado.")
        return documento

    def download(self, user: Usuario, documento_id: int) -> DocumentoProntuario:
        return self._get_visivel(user, documento_id, com_conteudo=True)

    # --- envio --------------------------------------------------------------
    def _check_atendimento(self, user: Usuario, prontuario_id: int, atendimento_id: int) -> None:
        atendimento = self.atendimentos.get(atendimento_id)
        if atendimento is None or atendimento.prontuario_id != prontuario_id:
            raise field_error("atendimento_id", "Este atendimento não pertence ao prontuário.")
        if user.perfil == PerfilUsuario.ALUNO:
            access.ensure_owner(user, atendimento, "Você só pode anexar documentos aos seus atendimentos.")
            fichas: list[Ficha] = list(atendimento.fichas)
            if not all(workflow.is_editable(f.status) and f.enviada_em is None for f in fichas):
                raise ConflictError("A ficha deste atendimento já foi enviada; anexe pelo prontuário.")
        elif not access.visible_atendimentos(user, [atendimento]):
            raise NotFoundError("Atendimento não encontrado.")

    def create(self, user: Usuario, prontuario_id: int, data: DocumentoCreate, arquivo) -> DocumentoProntuario:
        self._prontuario(prontuario_id)
        if arquivo is None or not arquivo.filename:
            raise field_error("arquivo", "Selecione o arquivo do documento.")
        limite = current_app.config["DOCUMENT_MAX_BYTES"]
        dados = arquivo.read(limite + 1)
        if len(dados) > limite:
            raise PayloadTooLargeError(f"Arquivo grande demais. O limite é {limite // (1024 * 1024)} MB.")
        if not dados:
            raise field_error("arquivo", "O arquivo está vazio.")
        mime, extensao = detect_mime(dados)
        if data.atendimento_id is not None:
            self._check_atendimento(user, prontuario_id, data.atendimento_id)
        documento = DocumentoProntuario(
            prontuario_id=prontuario_id,
            atendimento_id=data.atendimento_id,
            tipo=data.tipo,
            titulo=data.titulo,
            nome_arquivo=safe_filename(arquivo.filename, extensao),
            mime_type=mime,
            tamanho=len(dados),
            sha256=hashlib.sha256(dados).hexdigest(),
            conteudo=dados,
            data_documento=data.data_documento,
            assinado_por=data.assinado_por or None,
            observacao=data.observacao,
            enviado_por_id=user.id,
        )
        self.documentos.add(documento)
        database.commit()
        return self.documentos.get_with_content(documento.id)

    # --- remoção lógica -----------------------------------------------------
    def remove(self, user: Usuario, documento_id: int, data: DocumentoRemocao) -> None:
        documento = self._get_visivel(user, documento_id)
        if user.perfil not in _GESTORES:
            if documento.enviado_por_id != user.id:
                raise ForbiddenError("Só quem enviou o documento, a Coordenação ou a Responsável Técnica pode removê-lo.")
            if documento.atendimento is not None and not all(
                workflow.is_editable(f.status) and f.enviada_em is None for f in documento.atendimento.fichas
            ):
                raise ConflictError(
                    "Este documento faz parte de uma ficha já enviada. "
                    "Peça à Coordenação ou à Responsável Técnica para removê-lo."
                )
        documento.removido_em = utcnow()
        documento.removido_por_id = user.id
        documento.motivo_remocao = data.motivo
        database.commit()
