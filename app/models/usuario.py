from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String

from app.extensions import db
from app.models.enums import PerfilUsuario
from app.utils.time import utcnow


class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(150), nullable=False)
    email = Column(String(150), nullable=False, unique=True, index=True)
    senha_hash = Column(String(255), nullable=False)
    matricula = Column(String(30), unique=True, nullable=True)
    perfil = Column(Enum(PerfilUsuario), nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)
    atualizado_em = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class TokenRevogado(db.Model):
    """Lista de revogação (logout): `jti` dos JWTs que não valem mais."""

    __tablename__ = "tokens_revogados"

    id = Column(Integer, primary_key=True, autoincrement=True)
    jti = Column(String(64), nullable=False, unique=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    expira_em = Column(DateTime, nullable=False, index=True)
    revogado_em = Column(DateTime, nullable=False, default=utcnow)


class RecuperacaoSenha(db.Model):
    """Código de uso único enviado por e-mail para redefinir a senha."""

    __tablename__ = "recuperacoes_senha"

    id = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    codigo_hash = Column(String(64), nullable=False)
    expira_em = Column(DateTime, nullable=False)
    tentativas = Column(Integer, nullable=False, default=0)
    usado_em = Column(DateTime, nullable=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)


class ConviteAtivacao(db.Model):
    """Convite de uso único enviado por e-mail quando a Coordenação cadastra um Aluno/Professor."""

    __tablename__ = "convites_ativacao"

    id = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, unique=True)
    expira_em = Column(DateTime, nullable=False)
    usado_em = Column(DateTime, nullable=True)
    criado_em = Column(DateTime, nullable=False, default=utcnow)
