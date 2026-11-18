"""Criação e leitura do JWT de acesso."""
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app

from app.errors import UnauthorizedError
from app.models import Usuario


def create_access_token(usuario: Usuario) -> tuple[str, datetime]:
    """Gera o JWT do usuário. Retorna (token, expiração em UTC naive)."""
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=current_app.config["ACCESS_TOKEN_EXPIRE_MINUTES"])
    payload = {
        # PyJWT >= 2.10 exige `sub` como string
        "sub": str(usuario.id),
        "perfil": usuario.perfil.value,
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": expires,
    }
    token = jwt.encode(
        payload, current_app.config["SECRET_KEY"], algorithm=current_app.config["JWT_ALGORITHM"]
    )
    return token, expires.replace(tzinfo=None)


def decode_access_token(token: str) -> dict:
    try:
        claims = jwt.decode(
            token,
            current_app.config["SECRET_KEY"],
            algorithms=[current_app.config["JWT_ALGORITHM"]],
            options={"require": ["exp", "sub", "jti"]},
        )
        int(claims["sub"])
    except (jwt.PyJWTError, TypeError, ValueError) as exc:
        raise UnauthorizedError() from exc
    return claims
