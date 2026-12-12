"""Configuração da aplicação, lida de variáveis de ambiente (.env).

Cada ambiente é uma classe; `get_config()` escolhe a classe pela variável
`APP_ENV`. Para criar um novo ambiente basta herdar de `BaseConfig`.
"""
import os
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

_INSECURE_KEYS = {"", "substitua-por-uma-chave-aleatoria-forte", "dev-only-insecure-secret-key-change-me"}


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    return value if value not in (None, "") else default


def _bool(name: str, default: bool = False) -> bool:
    value = _env(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "sim"}


def _int(name: str, default: int) -> int:
    try:
        return int(_env(name, str(default)))
    except ValueError:
        return default


def _database_url() -> str:
    url = _env("DATABASE_URL")
    if url:
        return url
    user = quote_plus(_env("MYSQL_USER", "root"))
    password = quote_plus(_env("MYSQL_PASSWORD", "root"))
    host = _env("MYSQL_HOST", "localhost")
    port = _env("MYSQL_PORT", "3306")
    db = _env("MYSQL_DB", "clinica_odonto")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{db}?charset=utf8mb4"


class BaseConfig:
    PROJECT_NAME = _env("PROJECT_NAME", "Sistema de Prontuário Odontológico - API")
    API_V1_STR = _env("API_V1_STR", "/api/v1")
    ENABLE_DOCS = _bool("ENABLE_DOCS", True)

    # --- Banco de dados ---
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 3600}

    # --- Segurança / JWT ---
    SECRET_KEY = _env("SECRET_KEY", "dev-only-insecure-secret-key-change-me")
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = _int("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24)
    BCRYPT_ROUNDS = _int("BCRYPT_ROUNDS", 12)
    CORS_ORIGINS = [o.strip() for o in _env("CORS_ORIGINS", "*").split(",") if o.strip()]

    # --- Documentos do prontuário (guardados no banco: o TiDB limita cada registro a ~6 MB) ---
    DOCUMENT_MAX_BYTES = _int("DOCUMENT_MAX_BYTES", 5 * 1024 * 1024)
    PHOTO_MAX_BYTES = _int("PHOTO_MAX_BYTES", 2 * 1024 * 1024)
    MAX_CONTENT_LENGTH = DOCUMENT_MAX_BYTES + 1024 * 1024  # o arquivo + os campos do formulário

    # --- Regras de negócio ---
    SEED_TEST_USERS = _bool("SEED_TEST_USERS", False)
    SELF_REGISTRATION_ENABLED = _bool("SELF_REGISTRATION_ENABLED", True)
    CPF_STRICT_VALIDATION = _bool("CPF_STRICT_VALIDATION", False)
    # Em desenvolvimento, `python run.py` cria o banco/tabelas e as contas de teste sozinho.
    AUTO_BOOTSTRAP = _bool("AUTO_BOOTSTRAP", True)

    # --- Recuperação de senha ---
    PASSWORD_RESET_CODE_MINUTES = _int("PASSWORD_RESET_CODE_MINUTES", 15)
    PASSWORD_RESET_MAX_ATTEMPTS = _int("PASSWORD_RESET_MAX_ATTEMPTS", 5)

    # --- Convite de ativação (onboarding pela Coordenação) ---
    ACTIVATION_INVITE_HOURS = _int("ACTIVATION_INVITE_HOURS", 72)
    # Endereço público do app Flutter Web; o link do convite aponta para ele.
    FRONTEND_BASE_URL = _env("FRONTEND_BASE_URL", "http://localhost:3000")

    # --- E-mail institucional (Ser Educacional / UNINASSAU) ---
    # Domínios aceitos (e seus subdomínios) na recuperação de senha e nos convites.
    INSTITUTIONAL_EMAIL_DOMAINS = tuple(
        d.strip().lower().lstrip("@")
        for d in _env(
            "INSTITUTIONAL_EMAIL_DOMAINS",
            "sempreuninassau.com.br,uninassau.edu.br,uninassau.com.br,sereducacional.com",
        ).split(",")
        if d.strip()
    )

    # --- E-mail ---
    MAIL_PROVIDER = _env("MAIL_PROVIDER", "console")
    MAIL_FROM = _env("MAIL_FROM", "Odonto UNINASSAU <onboarding@resend.dev>")
    MAIL_TIMEOUT_SECONDS = _int("MAIL_TIMEOUT_SECONDS", 10)
    RESEND_API_KEY = _env("RESEND_API_KEY")
    MAILJET_API_KEY = _env("MAILJET_API_KEY")
    MAILJET_SECRET_KEY = _env("MAILJET_SECRET_KEY")
    SMTP_HOST = _env("SMTP_HOST")
    SMTP_PORT = _int("SMTP_PORT", 587)
    SMTP_USER = _env("SMTP_USER")
    SMTP_PASSWORD = _env("SMTP_PASSWORD")
    SMTP_USE_TLS = _bool("SMTP_USE_TLS", True)

    @classmethod
    def validate(cls) -> None:
        """Hook para validar a configuração ao subir a aplicação."""


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class ProductionConfig(BaseConfig):
    DEBUG = False

    @classmethod
    def validate(cls) -> None:
        if cls.SECRET_KEY in _INSECURE_KEYS or len(cls.SECRET_KEY) < 32:
            raise RuntimeError(
                "SECRET_KEY ausente ou fraca. Defina uma chave aleatória com 32+ "
                "caracteres no ambiente de produção."
            )
        if cls.SEED_TEST_USERS:
            raise RuntimeError("SEED_TEST_USERS não pode ficar ativo em produção.")


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = _env("TEST_DATABASE_URL", "sqlite://")
    SQLALCHEMY_ENGINE_OPTIONS = (
        {"pool_pre_ping": True}
        if not (_env("TEST_DATABASE_URL") or "").startswith("sqlite")
        and _env("TEST_DATABASE_URL")
        else {}
    )
    SECRET_KEY = "testing-secret-key-with-more-than-32-characters"
    BCRYPT_ROUNDS = 4
    SELF_REGISTRATION_ENABLED = True
    CPF_STRICT_VALIDATION = False
    SEED_TEST_USERS = False
    MAIL_PROVIDER = "console"
    PASSWORD_RESET_MAX_ATTEMPTS = 3


_CONFIGS = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config(name: str | None = None) -> type[BaseConfig]:
    env = (name or _env("APP_ENV", "development")).lower()
    try:
        return _CONFIGS[env]
    except KeyError as exc:
        raise RuntimeError(
            f"APP_ENV inválido: {env!r}. Use: {', '.join(_CONFIGS)}."
        ) from exc
