from flask import Blueprint

from app.errors import ForbiddenError
from app.models import PerfilUsuario

from app.api.helpers import responds, validate
from app.schemas.usuario import (
    UsuarioConviteCreate,
    UsuarioCreate,
    UsuarioDetailOut,
    UsuarioListQuery,
    UsuarioOut,
    UsuarioStatusUpdate,
    UsuarioUpdate,
)
from app.security import permissions
from app.security.auth import auth_required, current_user
from app.services.convites import ConviteService
from app.services.usuarios import UsuarioService

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")
service = UsuarioService()
convites = ConviteService()


@bp.get("/me")
@auth_required()
@responds(UsuarioOut)
def me():
    """Dados do usuário autenticado (identificado pelo token)."""
    return current_user()


def _so_recepcao(perfil) -> None:
    """A Responsável Técnica trabalha apenas com as contas da Recepção."""
    if current_user().perfil == PerfilUsuario.RESPONSAVEL_TECNICA and perfil != PerfilUsuario.RECEPCAO:
        raise ForbiddenError("A Responsável Técnica só pode consultar e criar contas da Recepção.")


@bp.get("")
@auth_required(*permissions.ADMIN, *permissions.RT)
@validate(query=UsuarioListQuery)
@responds(UsuarioOut, many=True)
def listar(query: UsuarioListQuery):
    """Lista usuários (filtros: perfil, ativo, busca). ADMIN; a RESPONSAVEL_TECNICA só com perfil=RECEPCAO."""
    _so_recepcao(query.perfil)
    return service.list(query)


@bp.post("")
@auth_required(*permissions.ADMIN, *permissions.RT)
@validate(body=UsuarioCreate)
@responds(UsuarioOut, status=201)
def criar(body: UsuarioCreate):
    """Cria um usuário com qualquer perfil. ADMIN; a RESPONSAVEL_TECNICA só cria contas da Recepção."""
    _so_recepcao(body.perfil)
    return service.create(body)


@bp.post("/convites")
@auth_required(*permissions.ADMIN)
@validate(body=UsuarioConviteCreate)
@responds(UsuarioOut, status=201)
def convidar(body: UsuarioConviteCreate):
    """Cadastra um Aluno/Professor inativo e envia por e-mail o link exclusivo de ativação. ADMIN."""
    return convites.invite(body)


@bp.get("/<int:usuario_id>")
@auth_required(*permissions.ADMIN)
@responds(UsuarioDetailOut)
def obter(usuario_id: int):
    """Consulta um usuário. ADMIN."""
    return service.get(usuario_id)


@bp.put("/<int:usuario_id>")
@auth_required(*permissions.ADMIN)
@validate(body=UsuarioUpdate)
@responds(UsuarioOut)
def atualizar(usuario_id: int, body: UsuarioUpdate):
    """Atualiza dados do usuário (campos omitidos são preservados). ADMIN."""
    return service.update(current_user(), usuario_id, body)


@bp.patch("/<int:usuario_id>/status")
@auth_required(*permissions.ADMIN)
@validate(body=UsuarioStatusUpdate)
@responds(UsuarioOut)
def alterar_status(usuario_id: int, body: UsuarioStatusUpdate):
    """Ativa ou inativa um usuário. ADMIN."""
    return service.set_status(current_user(), usuario_id, body.ativo)


@bp.delete("/<int:usuario_id>")
@auth_required(*permissions.ADMIN)
@responds(status=204)
def excluir(usuario_id: int):
    """Exclui um usuário sem vínculos (com vínculos: 409, inative-o). ADMIN."""
    service.delete(current_user(), usuario_id)
