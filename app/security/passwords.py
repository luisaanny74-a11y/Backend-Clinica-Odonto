"""Hash e verificação de senhas com bcrypt.

Usa a lib `bcrypt` diretamente (sem passlib). O formato `$2b$...` é o mesmo
gerado antes, então os hashes já gravados no banco continuam válidos.
"""
import bcrypt
from flask import current_app

_DUMMY_HASH: str | None = None


def hash_password(plain: str) -> str:
    rounds = current_app.config.get("BCRYPT_ROUNDS", 12)
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds)).decode("utf-8")


def verify_password(plain: str, hashed: str | None) -> bool:
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        # hash malformado ou senha acima do limite de 72 bytes do bcrypt
        return False


def burn_password_check(plain: str) -> None:
    """Gasta o mesmo tempo de uma verificação real (evita descobrir e-mails pelo tempo de resposta)."""
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password("senha-fantasma")
    verify_password(plain, _DUMMY_HASH)
