"""Envio de e-mails por provedores intercambiáveis.

Provedores (`MAIL_PROVIDER`):
  console  - apenas registra no log (desenvolvimento / testes)
  resend   - API HTTP do Resend (https://resend.com)  <- "serviço disponibilizado por uma API"
  mailjet  - API HTTP do Mailjet (https://www.mailjet.com), plano gratuito sem domínio próprio
  smtp     - qualquer servidor SMTP (587 = STARTTLS, 465 = SSL)

Para adicionar outro provedor (SendGrid, Brevo...) implemente `Mailer.send`
e registre-o em `_PROVIDERS`.
"""
from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import parseaddr

import requests
from flask import current_app

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None


class MailError(RuntimeError):
    pass


class Mailer:
    def __init__(self, config):
        self.config = config

    def send(self, message: MailMessage) -> None:  # pragma: no cover - interface
        raise NotImplementedError


class ConsoleMailer(Mailer):
    # Guarda o que foi "enviado" para os testes poderem ler o código.
    outbox: list[MailMessage] = []

    def send(self, message: MailMessage) -> None:
        ConsoleMailer.outbox.append(message)
        logger.info("[E-MAIL/console] Para: %s | Assunto: %s\n%s", message.to, message.subject, message.text)


class ResendMailer(Mailer):
    API_URL = "https://api.resend.com/emails"

    def send(self, message: MailMessage) -> None:
        api_key = self.config.get("RESEND_API_KEY")
        if not api_key:
            raise MailError("RESEND_API_KEY não configurada.")
        payload = {
            "from": self.config["MAIL_FROM"],
            "to": [message.to],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html:
            payload["html"] = message.html
        try:
            response = requests.post(
                self.API_URL,
                json=payload,
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=self.config["MAIL_TIMEOUT_SECONDS"],
            )
        except requests.RequestException as exc:
            raise MailError(f"Falha de rede ao chamar o Resend: {exc}") from exc
        if response.status_code >= 300:
            raise MailError(f"Resend respondeu {response.status_code}: {response.text[:200]}")


class MailjetMailer(Mailer):
    """Envio pela API v3.1 do Mailjet (HTTPS, funciona em hospedagens que bloqueiam SMTP).

    O remetente (`MAIL_FROM`) precisa estar verificado na conta do Mailjet.
    """

    API_URL = "https://api.mailjet.com/v3.1/send"

    def send(self, message: MailMessage) -> None:
        api_key = self.config.get("MAILJET_API_KEY")
        secret_key = self.config.get("MAILJET_SECRET_KEY")
        if not api_key or not secret_key:
            raise MailError("MAILJET_API_KEY e MAILJET_SECRET_KEY precisam estar configuradas.")
        sender_name, sender_email = parseaddr(self.config["MAIL_FROM"])
        if not sender_email:
            raise MailError("MAIL_FROM inválido.")
        sender = {"Email": sender_email}
        if sender_name:
            sender["Name"] = sender_name
        item = {
            "From": sender,
            "To": [{"Email": message.to}],
            "Subject": message.subject,
            "TextPart": message.text,
        }
        if message.html:
            item["HTMLPart"] = message.html
        try:
            response = requests.post(
                self.API_URL,
                json={"Messages": [item]},
                auth=(api_key, secret_key),
                timeout=self.config["MAIL_TIMEOUT_SECONDS"],
            )
        except requests.RequestException as exc:
            raise MailError(f"Falha de rede ao chamar o Mailjet: {exc}") from exc
        if response.status_code >= 300:
            raise MailError(f"Mailjet respondeu {response.status_code}: {response.text[:200]}")


class SmtpMailer(Mailer):
    def send(self, message: MailMessage) -> None:
        host = self.config.get("SMTP_HOST")
        if not host:
            raise MailError("SMTP_HOST não configurado.")
        email = EmailMessage()
        email["From"] = self.config["MAIL_FROM"]
        email["To"] = message.to
        email["Subject"] = message.subject
        email.set_content(message.text)
        if message.html:
            email.add_alternative(message.html, subtype="html")
        try:
            port = self.config["SMTP_PORT"]
            use_ssl = port == 465  # SSL implícito; nas demais portas usa STARTTLS (SMTP_USE_TLS)
            smtp_class = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
            with smtp_class(host, port, timeout=self.config["MAIL_TIMEOUT_SECONDS"]) as smtp:
                if self.config["SMTP_USE_TLS"] and not use_ssl:
                    smtp.starttls()
                if self.config.get("SMTP_USER"):
                    smtp.login(self.config["SMTP_USER"], self.config.get("SMTP_PASSWORD") or "")
                smtp.send_message(email, from_addr=parseaddr(self.config["MAIL_FROM"])[1])
        except (smtplib.SMTPException, OSError) as exc:
            raise MailError(f"Falha ao enviar por SMTP: {exc}") from exc


_PROVIDERS: dict[str, type[Mailer]] = {
    "console": ConsoleMailer,
    "resend": ResendMailer,
    "mailjet": MailjetMailer,
    "smtp": SmtpMailer,
}


def get_mailer() -> Mailer:
    name = (current_app.config.get("MAIL_PROVIDER") or "console").lower()
    try:
        return _PROVIDERS[name](current_app.config)
    except KeyError as exc:
        raise MailError(f"MAIL_PROVIDER inválido: {name!r}.") from exc


def send_mail(message: MailMessage) -> None:
    get_mailer().send(message)
