"""Provedor de e-mail Mailjet: monta a requisição correta e trata erros (sem rede real)."""
import pytest
import requests

from app import create_app
from app.integrations import mail
from app.integrations.mail import MailError, MailMessage, MailjetMailer

CONFIG = {
    "MAILJET_API_KEY": "chave",
    "MAILJET_SECRET_KEY": "segredo",
    "MAIL_FROM": "Odonto UNINASSAU <remetente@exemplo.com>",
    "MAIL_TIMEOUT_SECONDS": 5,
}
MSG = MailMessage(to="aluno@sempreuninassau.com.br", subject="Assunto", text="texto", html="<p>html</p>")


class FakeResponse:
    def __init__(self, status_code=200, text="{}"):
        self.status_code = status_code
        self.text = text


def test_mailjet_envia_payload_e_credenciais(monkeypatch):
    captured = {}

    def fake_post(url, json=None, auth=None, timeout=None):
        captured.update(url=url, json=json, auth=auth, timeout=timeout)
        return FakeResponse(200)

    monkeypatch.setattr(mail.requests, "post", fake_post)
    MailjetMailer(CONFIG).send(MSG)

    assert captured["url"] == "https://api.mailjet.com/v3.1/send"
    assert captured["auth"] == ("chave", "segredo")
    item = captured["json"]["Messages"][0]
    assert item["From"] == {"Email": "remetente@exemplo.com", "Name": "Odonto UNINASSAU"}
    assert item["To"] == [{"Email": "aluno@sempreuninassau.com.br"}]
    assert item["Subject"] == "Assunto"
    assert item["TextPart"] == "texto"
    assert item["HTMLPart"] == "<p>html</p>"


def test_mailjet_sem_chaves_levanta_erro():
    with pytest.raises(MailError):
        MailjetMailer({**CONFIG, "MAILJET_SECRET_KEY": None}).send(MSG)


def test_mailjet_resposta_de_erro_levanta_mail_error(monkeypatch):
    monkeypatch.setattr(mail.requests, "post", lambda *a, **k: FakeResponse(401, "unauthorized"))
    with pytest.raises(MailError, match="401"):
        MailjetMailer(CONFIG).send(MSG)


def test_mailjet_falha_de_rede_levanta_mail_error(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("sem rede")

    monkeypatch.setattr(mail.requests, "post", boom)
    with pytest.raises(MailError, match="rede"):
        MailjetMailer(CONFIG).send(MSG)


def test_provedor_mailjet_esta_registrado():
    app = create_app("testing")
    app.config["MAIL_PROVIDER"] = "mailjet"
    with app.app_context():
        assert isinstance(mail.get_mailer(), MailjetMailer)
