"""Textos dos e-mails do sistema (convite de ativação, confirmação de conta e recuperação de senha)."""
from __future__ import annotations

from markupsafe import escape

from app.integrations.mail import MailMessage

_NAVY = "#082B5C"
_GOLD = "#FFC900"


def _layout(titulo: str, corpo_html: str) -> str:
    return (
        "<div style='font-family:Arial,sans-serif;max-width:520px;margin:0 auto;"
        "border:1px solid #DCE3ED;border-radius:12px;overflow:hidden'>"
        f"<div style='background:{_NAVY};padding:18px 24px;color:#fff;font-size:18px;font-weight:bold'>"
        f"Odonto UNINASSAU</div><div style='padding:24px;color:#102B53'>"
        f"<h2 style='margin-top:0'>{escape(titulo)}</h2>{corpo_html}</div></div>"
    )


def convite_ativacao(*, nome: str, email: str, perfil_label: str, link: str, horas: int) -> MailMessage:
    text = (
        f"Olá, {nome}.\n\n"
        f"A Coordenação da clínica cadastrou você como {perfil_label} no sistema Odonto UNINASSAU.\n"
        "Para ativar sua conta e definir sua senha, acesse o link abaixo:\n\n"
        f"{link}\n\n"
        f"O link vale por {horas} horas e só pode ser usado uma vez. "
        f"Na tela de ativação, informe o e-mail institucional {email}.\n\n"
        "Se você não esperava este convite, ignore esta mensagem."
    )
    html = _layout(
        "Ative sua conta",
        f"<p>Olá, {escape(nome)}.</p>"
        f"<p>A Coordenação da clínica cadastrou você como <b>{escape(perfil_label)}</b> no sistema "
        "Odonto UNINASSAU.</p><p>Para ativar sua conta e definir sua senha, clique no botão abaixo:</p>"
        f"<p style='text-align:center;margin:28px 0'><a href='{escape(link)}' style='background:{_GOLD};"
        f"color:{_NAVY};padding:12px 26px;border-radius:8px;text-decoration:none;font-weight:bold'>"
        "Ativar minha conta</a></p>"
        f"<p style='font-size:13px;color:#526987'>O link vale por {horas} horas e só pode ser usado uma vez. "
        f"Na tela de ativação, informe o e-mail institucional <b>{escape(email)}</b>.</p>"
        f"<p style='font-size:12px;color:#526987'>Se o botão não funcionar, copie e cole no navegador:<br>"
        f"{escape(link)}</p>"
        "<p style='font-size:12px;color:#888'>Se você não esperava este convite, ignore esta mensagem.</p>",
    )
    return MailMessage(to=email, subject="Ative sua conta - Odonto UNINASSAU", text=text, html=html)


def conta_ativada(*, nome: str, email: str) -> MailMessage:
    text = (
        f"Olá, {nome}.\n\n"
        "Conta ativada com sucesso! Sua senha foi definida e você já pode entrar na plataforma "
        f"Odonto UNINASSAU com o e-mail {email}.\n\n"
        "Se você não realizou esta ativação, avise a Coordenação imediatamente."
    )
    html = _layout(
        "Conta ativada com sucesso",
        f"<p>Olá, {escape(nome)}.</p>"
        "<p>Sua senha foi definida e você já pode entrar na plataforma Odonto UNINASSAU com o e-mail "
        f"<b>{escape(email)}</b>.</p>"
        "<p style='font-size:13px;color:#526987'>Se você não realizou esta ativação, avise a "
        "Coordenação imediatamente.</p>",
    )
    return MailMessage(to=email, subject="Conta ativada com sucesso - Odonto UNINASSAU", text=text, html=html)


def recuperacao_senha(*, nome: str, email: str, codigo: str, minutos: int) -> MailMessage:
    text = (
        f"Olá, {nome}.\n\n"
        f"Seu código para redefinir a senha é: {codigo}\n"
        f"Ele vale por {minutos} minutos e só pode ser usado uma vez.\n\n"
        "Se você não pediu a recuperação, ignore esta mensagem."
    )
    html = (
        "<div style='font-family:Arial,sans-serif;max-width:480px'>"
        "<h2 style='color:#4B16D1'>Recuperação de senha</h2>"
        f"<p>Olá, {escape(nome)}.</p><p>Seu código para redefinir a senha é:</p>"
        f"<p style='font-size:32px;letter-spacing:8px;font-weight:bold'>{codigo}</p>"
        f"<p>Ele vale por {minutos} minutos e só pode ser usado uma vez.</p>"
        "<p style='color:#666'>Se você não pediu a recuperação, ignore esta mensagem.</p></div>"
    )
    return MailMessage(to=email, subject="Recuperação de senha - Odonto UNINASSAU", text=text, html=html)
