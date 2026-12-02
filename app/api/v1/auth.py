from flask import Blueprint

from app.api.helpers import responds, validate
from app.schemas.auth import AtivarContaIn, LoginIn, RecuperarSenhaIn, RedefinirSenhaIn, RegistroIn, TokenOut
from app.schemas.common import MessageOut
from app.schemas.usuario import UsuarioOut
from app.security.auth import auth_required, current_claims, current_user
from app.services.auth import AuthService
from app.services.convites import ConviteService

bp = Blueprint("auth", __name__, url_prefix="/auth")
service = AuthService()
convites = ConviteService()


@bp.post("/registro")
@validate(body=RegistroIn)
@responds(UsuarioOut, status=201)
def registrar(body: RegistroIn):
    """Cadastro público (e-mail e senha). A conta nasce ALUNO e inativa até um ADMIN ativá-la."""
    return service.register(body)


@bp.post("/login")
@validate(body=LoginIn)
@responds(TokenOut)
def login(body: LoginIn):
    """Autentica por e-mail e senha e devolve o JWT Bearer + dados do usuário."""
    token, expires_in, usuario = service.login(body)
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in, "usuario": usuario}


@bp.post("/logout")
@auth_required()
@responds(MessageOut)
def logout():
    """Encerra a sessão: o token atual é revogado e deixa de valer imediatamente."""
    service.logout(current_user(), current_claims())
    return {"message": "Sessão encerrada com sucesso."}


@bp.post("/recuperar-senha")
@validate(body=RecuperarSenhaIn)
@responds(MessageOut)
def recuperar_senha(body: RecuperarSenhaIn):
    """Envia por e-mail um código de 6 dígitos. A resposta é a mesma exista ou não o e-mail."""
    service.request_password_reset(body)
    return {"message": "Se o e-mail estiver cadastrado, você receberá um código para redefinir a senha."}


@bp.post("/redefinir-senha")
@validate(body=RedefinirSenhaIn)
@responds(MessageOut)
def redefinir_senha(body: RedefinirSenhaIn):
    """Redefine a senha usando o código recebido por e-mail."""
    service.reset_password(body)
    return {"message": "Senha redefinida com sucesso."}


@bp.post("/ativar-conta")
@validate(body=AtivarContaIn)
@responds(MessageOut)
def ativar_conta(body: AtivarContaIn):
    """Ativa a conta convidada: valida o link, define a senha e envia o e-mail de confirmação."""
    convites.activate(body)
    return {"message": "Conta ativada com sucesso. Você já pode entrar na plataforma."}
