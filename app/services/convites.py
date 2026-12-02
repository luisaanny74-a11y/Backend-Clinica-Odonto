"""Onboarding pela Coordenação: convite (link exclusivo) e ativação da conta pelo usuário."""
from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from datetime import timedelta
from urllib.parse import quote

from flask import current_app

from app import database
from app.errors import AppError, BadRequestError, ConflictError
from app.integrations import email_templates
from app.integrations.mail import MailError, send_mail
from app.models import ConviteAtivacao, PerfilUsuario, Usuario
from app.repositories.usuarios import ConviteAtivacaoRepository, UsuarioRepository
from app.schemas.auth import AtivarContaIn
from app.schemas.usuario import UsuarioConviteCreate
from app.security.passwords import hash_password
from app.utils.time import utcnow

logger = logging.getLogger(__name__)

# Convites são permitidos apenas para quem a Coordenação cadastra por este fluxo.
PERFIS_CONVIDAVEIS = {PerfilUsuario.ALUNO: "Aluno", PerfilUsuario.PROFESSOR: "Professor"}


class MailDeliveryError(AppError):
    status_code = 502
    default_message = "Não foi possível enviar o e-mail. Tente novamente."


class ConviteService:
    def __init__(self, usuarios=None, convites=None):
        self.usuarios = usuarios or UsuarioRepository()
        self.convites = convites or ConviteAtivacaoRepository()

    @staticmethod
    def _hash_token(token: str) -> str:
        key = current_app.config["SECRET_KEY"].encode("utf-8")
        return hmac.new(key, token.encode("utf-8"), hashlib.sha256).hexdigest()

    @staticmethod
    def _link(token: str) -> str:
        base = current_app.config["FRONTEND_BASE_URL"].rstrip("/")
        return f"{base}/?convite={quote(token)}"

    # --- Coordenação cadastra e convida ---------------------------------------
    def invite(self, data: UsuarioConviteCreate) -> Usuario:
        """Cria a conta *inativa* e envia o link de ativação. Se o e-mail falhar, nada é gravado."""
        if data.perfil not in PERFIS_CONVIDAVEIS:
            raise BadRequestError("O convite por e-mail é exclusivo para os perfis Aluno e Professor.")
        if self.usuarios.get_by_email(data.email):
            raise ConflictError("E-mail já cadastrado.")
        if data.matricula and self.usuarios.get_by_matricula(data.matricula):
            raise ConflictError("Matrícula já cadastrada.")

        horas = current_app.config["ACTIVATION_INVITE_HOURS"]
        token = secrets.token_urlsafe(32)
        usuario = Usuario(
            nome=data.nome,
            email=data.email,
            # senha inutilizável até a ativação: ninguém conhece este valor
            senha_hash=hash_password(secrets.token_urlsafe(24)),
            matricula=data.matricula,
            perfil=data.perfil,
            ativo=False,
        )
        self.usuarios.add(usuario)
        database.flush()
        self.convites.add(
            ConviteAtivacao(
                usuario_id=usuario.id,
                token_hash=self._hash_token(token),
                expira_em=utcnow() + timedelta(hours=horas),
            )
        )
        message = email_templates.convite_ativacao(
            nome=usuario.nome,
            email=usuario.email,
            perfil_label=PERFIS_CONVIDAVEIS[usuario.perfil],
            link=self._link(token),
            horas=horas,
        )
        try:
            send_mail(message)
        except MailError as exc:
            database.rollback()
            logger.exception("Falha ao enviar o convite de ativação.")
            raise MailDeliveryError(
                "Não foi possível enviar o e-mail de convite. O cadastro não foi criado; tente novamente."
            ) from exc
        database.commit("E-mail ou matrícula já cadastrados.")
        return usuario

    # --- Usuário ativa a conta pelo link ----------------------------------------
    def activate(self, data: AtivarContaIn) -> Usuario:
        invalid = BadRequestError("Link de ativação inválido ou expirado. Peça um novo convite à Coordenação.")
        convite = self.convites.get_by_token_hash(self._hash_token(data.token))
        if convite is None or convite.usado_em is not None or convite.expira_em < utcnow():
            raise invalid
        usuario = self.usuarios.get(convite.usuario_id)
        if usuario is None:
            raise invalid
        if usuario.email != data.email:
            raise BadRequestError("O e-mail informado não corresponde ao convite recebido.")

        usuario.senha_hash = hash_password(data.senha)
        usuario.ativo = True
        convite.usado_em = utcnow()
        self.convites.invalidate_all(usuario.id)
        database.commit()

        try:
            send_mail(email_templates.conta_ativada(nome=usuario.nome, email=usuario.email))
        except MailError:
            # A conta já está ativa; a falha do e-mail de confirmação não deve desfazer isso.
            logger.exception("Não foi possível enviar o e-mail de confirmação de ativação.")
        return usuario
