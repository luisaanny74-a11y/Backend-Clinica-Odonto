from __future__ import annotations

from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, Index, Integer, LargeBinary, String, Text
from sqlalchemy.dialects.mysql import MEDIUMBLOB
from sqlalchemy.orm import deferred, relationship

from app.extensions import db
from app.models.enums import TipoDocumento
from app.utils.time import utcnow


class DocumentoProntuario(db.Model):
    """Exame ou documento anexado ao prontuário (PDF, imagem ou Word).

    O arquivo fica na coluna `conteudo` (MEDIUMBLOB no MySQL/TiDB). A coluna é carregada só
    quando o arquivo é baixado, para a lista de documentos continuar leve.
    A remoção é lógica: `removido_*` guarda quem tirou da lista, quando e por quê.
    """

    __tablename__ = "documentos_prontuario"
    __table_args__ = (Index("ix_documentos_prontuario_prontuario_atendimento", "prontuario_id", "atendimento_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    prontuario_id = Column(Integer, ForeignKey("prontuarios.id"), nullable=False)
    atendimento_id = Column(Integer, ForeignKey("atendimentos.id"), nullable=True)
    tipo = Column(Enum(TipoDocumento), nullable=False)
    titulo = Column(String(150), nullable=False)
    nome_arquivo = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    tamanho = Column(Integer, nullable=False)
    sha256 = Column(String(64), nullable=False)
    conteudo = deferred(Column(LargeBinary().with_variant(MEDIUMBLOB(), "mysql"), nullable=False))
    data_documento = Column(Date, nullable=True)
    assinado_por = Column(String(150), nullable=True)
    observacao = Column(Text, nullable=True)
    enviado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    enviado_em = Column(DateTime, nullable=False, default=utcnow)
    removido_em = Column(DateTime, nullable=True)
    removido_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    motivo_remocao = Column(Text, nullable=True)

    prontuario = relationship("Prontuario")
    atendimento = relationship("Atendimento")
    remetente = relationship("Usuario", foreign_keys=[enviado_por_id])

    @property
    def enviado_por(self) -> str | None:
        return self.remetente.nome if self.remetente is not None else None
