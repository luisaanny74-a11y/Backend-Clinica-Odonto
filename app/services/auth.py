"""Autenticação: registro, login, logout e recuperação de senha."""
from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app
from markupsafe import escape

from app import database
from app.errors import BadRequestError, ConflictError, ForbiddenError, UnauthorizedError
from app.integrations.mail import MailError, MailMessage, send_mail
from app.models import PerfilUsuario, RecuperacaoSenha, TokenRevogado, Usuario
from app.repositories.usuarios import RecuperacaoSenhaRepository, TokenRevogadoRepository, UsuarioRepository
from app.schemas.auth import LoginIn, RecuperarSenhaIn, RedefinirSenhaIn, RegistroIn
from app.security.passwords import burn_password_check, hash_password, verify_password
from app.security.tokens import create_access_token
from app.utils.time import utcnow

logger = logging.getLogger(__name__)

# Evita "bombardeio" de e-mails: no máximo um código novo por janela.
RESET_REQUEST_COOLDOWN_SECONDS = 60


class AuthService:
    def __init__(self, usuarios=None, tokens=None, resets=None):
        self.usuarios = usuarios or UsuarioRepository()
        self.tokens = tokens or TokenRevogadoRepository()
        self.resets = resets or RecuperacaoSenhaRepository()

    # --- Cadastro público ---------------------------------------------------
    def register(self, data: RegistroIn) -> Usuario:
        """Cria uma conta ALUNO **inativa**; um ADMIN precisa ativá-la.

        Em um sistema clínico, ninguém ganha acesso a prontuários apenas por se cadastrar.
        """
        if not current_app.config["SELF_REGISTRATION_ENABLED"]:
            raise ForbiddenError("O cadastro público está desabilitado. Solicite a criação da conta ao administrador.")
        if self.usuarios.get_by_email(data.email):
            raise ConflictError("E-mail já cadastrado.")
        if data.matricula and self.usuarios.get_by_matricula(data.matricula):
            raise ConflictError("Matrícula já cadastrada.")

        usuario = Usuario(
            nome=data.nome,
            email=data.email,
            senha_hash=hash_password(data.senha),
            matricula=data.matricula,
            perfil=PerfilUsuario.ALUNO,
            ativo=False,
        )
        self.usuarios.add(usuario)
        database.commit("E-mail ou matrícula já cadastrados.")
        return usuario

    # --- Login / logout -------------------------------------------------------
    def login(self, data: LoginIn) -> tuple[str, int, Usuario]:
        usuario = self.usuarios.get_by_email(data.email)
        if usuario is None:
            burn_password_check(data.senha)
            raise UnauthorizedError("Credenciais inválidas.")
        if not verify_password(data.senha, usuario.senha_hash):
            raise UnauthorizedError("Credenciais inválidas.")
        if not usuario.ativo:
            raise UnauthorizedError("Usuário inativo. Procure o administrador.")
        token, _expires = create_access_token(usuario)
        return token, current_app.config["ACCESS_TOKEN_EXPIRE_MINUTES"] * 60, usuario

    def logout(self, usuario: Usuario, claims: dict) -> None:
        """Revoga o token atual (lista de revogação) — o JWT deixa de valer imediatamente."""
        jti = claims["jti"]
        if not self.tokens.is_revoked(jti):
            expira_em = datetime.fromtimestamp(claims["exp"], timezone.utc).replace(tzinfo=None)
            self.tokens.add(TokenRevogado(jti=jti, usuario_id=usuario.id, expira_em=expira_em))
        self.tokens.purge_expired()
        try:
            database.commit()
        except ConflictError:
            # logout concorrente do mesmo token: já está revogado, e isso é o que importa
            pass

    # --- Recuperação de senha -------------------------------------------------
    @staticmethod
    def _hash_code(usuario_id: int, code: str) -> str:
        key = current_app.config["SECRET_KEY"].encode("utf-8")
        return hmac.new(key, f"{usuario_id}:{code}".encode("utf-8"), hashlib.sha256).hexdigest()

    def request_password_reset(self, data: RecuperarSenhaIn) -> None:
        """Envia um código de 6 dígitos por e-mail.

        Sempre "sucesso" para quem chama, existindo ou não o e-mail
        (não revela quais e-mails estão cadastrados).
        """
        usuario = self.usuarios.get_by_email(data.email)
        if usuario is None or not usuario.ativo:
            return

        pending = self.resets.get_pending(usuario.id)
        if pending and (utcnow() - pending.criado_em).total_seconds() < RESET_REQUEST_COOLDOWN_SECONDS:
            return

        minutes = current_app.config["PASSWORD_RESET_CODE_MINUTES"]
        code = f"{secrets.randbelow(10**6):06d}"
        self.resets.invalidate_all(usuario.id)
        self.resets.add(
            RecuperacaoSenha(
                usuario_id=usuario.id,
                codigo_hash=self._hash_code(usuario.id, code),
                expira_em=utcnow() + timedelta(minutes=minutes),
            )
        )
        database.commit()

        message = MailMessage(
            to=usuario.email,
            subject="Recuperação de senha - Odonto UNINASSAU",
            text=(
                f"Olá, {usuario.nome}.\n\n"
                f"Seu código para redefinir a senha é: {code}\n"
                f"Ele vale por {minutes} minutos e só pode ser usado uma vez.\n\n"
                "Se você não pediu a recuperação, ignore esta mensagem."
            ),
            html=(
                f"<div style='font-family:Arial,sans-serif;max-width:480px'>"
                f"<h2 style='color:#4B16D1'>Recuperação de senha</h2>"
                f"<p>Olá, {escape(usuario.nome)}.</p><p>Seu código para redefinir a senha é:</p>"
                f"<p style='font-size:32px;letter-spacing:8px;font-weight:bold'>{code}</p>"
                f"<p>Ele vale por {minutes} minutos e só pode ser usado uma vez.</p>"
                f"<p style='color:#666'>Se você não pediu a recuperação, ignore esta mensagem.</p></div>"
            ),
        )
        try:
            send_mail(message)
        except MailError:
            # O cliente recebe a mesma resposta; o erro fica no log para o operador.
            logger.exception("Não foi possível enviar o e-mail de recuperação de senha.")

    def reset_password(self, data: RedefinirSenhaIn) -> None:
        invalid = BadRequestError("Código inválido ou expirado.")
        usuario = self.usuarios.get_by_email(data.email)
        if usuario is None or not usuario.ativo:
            raise invalid

        recovery = self.resets.get_pending(usuario.id)
        max_attempts = current_app.config["PASSWORD_RESET_MAX_ATTEMPTS"]
        if recovery is None or recovery.expira_em < utcnow() or recovery.tentativas >= max_attempts:
            raise invalid

        expected = self._hash_code(usuario.id, data.codigo)
        if not hmac.compare_digest(recovery.codigo_hash, expected):
            recovery.tentativas += 1
            database.commit()
            raise invalid

        usuario.senha_hash = hash_password(data.nova_senha)
        recovery.usado_em = utcnow()
        self.resets.invalidate_all(usuario.id)
        database.commit()
