"""Exceções de aplicação e tratamento centralizado de erros HTTP.

Toda resposta de erro segue o formato do contrato da API:
    {"detail": "Mensagem clara para o cliente."}
Erros de validação (422) incluem também a lista `errors` com os campos.
"""
from __future__ import annotations

from flask import Flask, jsonify
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError, ProgrammingError
from werkzeug.exceptions import HTTPException


class AppError(Exception):
    """Erro de negócio/HTTP lançado por serviços e camada de API."""

    status_code = 400
    default_message = "Requisição inválida."

    def __init__(self, message: str | None = None, *, errors: list[dict] | None = None,
                 extra: dict | None = None):
        self.message = message or self.default_message
        self.errors = errors
        self.extra = extra
        super().__init__(self.message)

    def to_dict(self) -> dict:
        body: dict = {"detail": self.message}
        if self.extra:
            body.update(self.extra)
        if self.errors:
            body["errors"] = self.errors
        return body


class BadRequestError(AppError):
    status_code = 400
    default_message = "Requisição inválida."


class UnauthorizedError(AppError):
    status_code = 401
    default_message = "Autenticação ausente ou inválida."


class ForbiddenError(AppError):
    status_code = 403
    default_message = "Usuário sem permissão para executar esta ação."


class NotFoundError(AppError):
    status_code = 404
    default_message = "Recurso não encontrado."


class ConflictError(AppError):
    status_code = 409
    default_message = "Conflito com o estado atual do recurso."


class PayloadTooLargeError(AppError):
    status_code = 413
    default_message = "Arquivo grande demais."


class UnsupportedMediaTypeError(AppError):
    status_code = 415
    default_message = "Formato de arquivo não aceito."


class UnprocessableError(AppError):
    status_code = 422
    default_message = "Dados inválidos."


# --- Mensagens de validação em português -------------------------------------
_PYDANTIC_MESSAGES = {
    "missing": "Campo obrigatório.",
    "string_too_short": "Texto curto demais.",
    "string_too_long": "Texto longo demais.",
    "string_type": "Deve ser um texto.",
    "int_parsing": "Deve ser um número inteiro.",
    "int_type": "Deve ser um número inteiro.",
    "float_parsing": "Deve ser um número.",
    "float_type": "Deve ser um número.",
    "bool_parsing": "Deve ser verdadeiro ou falso.",
    "bool_type": "Deve ser verdadeiro ou falso.",
    "greater_than_equal": "Valor abaixo do mínimo permitido.",
    "less_than_equal": "Valor acima do máximo permitido.",
    "date_parsing": "Data inválida. Use o formato AAAA-MM-DD.",
    "date_from_datetime_parsing": "Data inválida. Use o formato AAAA-MM-DD.",
    "date_type": "Data inválida. Use o formato AAAA-MM-DD.",
    "enum": "Valor não permitido.",
    "extra_forbidden": "Campo não permitido.",
    "model_type": "O corpo da requisição deve ser um objeto JSON.",
    "dict_type": "O corpo da requisição deve ser um objeto JSON.",
}


def validation_errors(exc: ValidationError) -> list[dict]:
    errors = []
    for item in exc.errors():
        loc = [str(part) for part in item.get("loc", ())]
        message = _PYDANTIC_MESSAGES.get(item["type"])
        if message is None:
            message = str(item.get("msg", "Valor inválido.")).removeprefix("Value error, ")
        errors.append({"campo": ".".join(loc) or None, "mensagem": message})
    return errors


def unprocessable_from(exc: ValidationError) -> UnprocessableError:
    return UnprocessableError(
        "Dados inválidos. Revise os campos informados.", errors=validation_errors(exc)
    )


_HTTP_MESSAGES = {
    400: "Requisição inválida.",
    401: "Autenticação ausente ou inválida.",
    403: "Usuário sem permissão para executar esta ação.",
    404: "Recurso não encontrado.",
    405: "Método HTTP não permitido para este recurso.",
    413: "Arquivo grande demais. O limite é 5 MB.",
    415: "Tipo de conteúdo não suportado. Envie JSON.",
}


# --- Diagnóstico de erros do MySQL ------------------------------------------
_BOOTSTRAP_HINT = "Rode `python -m flask --app run bootstrap` na pasta do backend."
_DB_HINTS = {
    1045: "Acesso negado ao MySQL: confira usuário e senha (MYSQL_USER/MYSQL_PASSWORD ou DATABASE_URL no .env).",
    1049: "O banco de dados não existe. " + _BOOTSTRAP_HINT,
    1146: "As tabelas do banco não foram criadas. " + _BOOTSTRAP_HINT,
    1054: "O esquema do banco está desatualizado (coluna ausente). " + _BOOTSTRAP_HINT,
    2002: "MySQL inacessível: confirme que o serviço está ligado (host/porta no .env).",
    2003: "MySQL inacessível: confirme que o serviço está ligado (host/porta no .env).",
}
_GENERIC_DB_MESSAGE = "Serviço temporariamente indisponível. Tente novamente."


def describe_db_error(exc: DBAPIError, *, verbose: bool = True) -> str:
    """Traduz o código de erro do MySQL numa instrução objetiva (só fora de produção)."""
    if not verbose:
        return _GENERIC_DB_MESSAGE
    args = getattr(getattr(exc, "orig", None), "args", ()) or ()
    code = args[0] if args and isinstance(args[0], int) else None
    return _DB_HINTS.get(code, _GENERIC_DB_MESSAGE)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError):
        response = jsonify(exc.to_dict())
        response.status_code = exc.status_code
        if exc.status_code == 401:
            response.headers["WWW-Authenticate"] = "Bearer"
        return response

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError):
        return handle_app_error(unprocessable_from(exc))

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        code = exc.code or 500
        response = jsonify({"detail": _HTTP_MESSAGES.get(code, exc.description)})
        response.status_code = code
        if code == 405 and getattr(exc, "valid_methods", None):
            response.headers["Allow"] = ", ".join(exc.valid_methods)
        return response

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(exc: IntegrityError):
        app.logger.warning("Violação de integridade: %s", exc)
        return handle_app_error(ConflictError("Registro duplicado ou referenciado por outros dados."))

    @app.errorhandler(OperationalError)
    @app.errorhandler(ProgrammingError)
    def handle_database_error(exc: DBAPIError):
        """Banco fora do ar, credenciais erradas, banco/tabelas inexistentes: 503 com orientação."""
        app.logger.error("Erro de banco de dados: %s", exc)
        response = jsonify({"detail": describe_db_error(exc, verbose=app.config.get("ENV_NAME") != "production")})
        response.status_code = 503
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        app.logger.exception("Erro inesperado: %s", exc)
        response = jsonify({"detail": "Erro interno do servidor."})
        response.status_code = 500
        return response
