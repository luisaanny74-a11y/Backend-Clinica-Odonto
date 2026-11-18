"""Autenticação (JWT Bearer) e autorização por perfil.

Uso nas rotas:

    @bp.get("/algo")
    @auth_required(*permissions.CLINICAL)   # sem argumentos = qualquer usuário autenticado
    def algo(): ...
"""
from __future__ import annotations

from functools import wraps

from flask import g, request

from app.errors import ForbiddenError, UnauthorizedError
from app.models import Usuario
from app.repositories.usuarios import TokenRevogadoRepository, UsuarioRepository
from app.security.tokens import decode_access_token

_usuarios = UsuarioRepository()
_tokens = TokenRevogadoRepository()


def _bearer_token() -> str:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise UnauthorizedError()
    return token.strip()


def authenticate() -> Usuario:
    """Valida o token, confere revogação (logout) e carrega o usuário ativo."""
    claims = decode_access_token(_bearer_token())
    if _tokens.is_revoked(claims["jti"]):
        raise UnauthorizedError("Sessão encerrada. Faça login novamente.")
    usuario = _usuarios.get_active(int(claims["sub"]))
    if usuario is None:
        raise UnauthorizedError()
    g.current_user = usuario
    g.token_claims = claims
    return usuario


def current_user() -> Usuario:
    return g.current_user


def current_claims() -> dict:
    return g.token_claims


def auth_required(*perfis):
    """Exige autenticação e, se informado, que o perfil esteja entre `perfis`."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            usuario = authenticate()
            if perfis and usuario.perfil not in perfis:
                raise ForbiddenError()
            return view(*args, **kwargs)

        wrapper.__openapi__ = {**getattr(view, "__openapi__", {}), "auth": True, "roles": perfis}
        return wrapper

    return decorator
