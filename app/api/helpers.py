"""Decorators que deixam as rotas finas: validam a entrada e serializam a saída.

    @bp.post("")
    @auth_required(*permissions.ADMIN)
    @validate(body=UsuarioCreate)
    @responds(UsuarioOut, status=201)
    def criar(body): return service.create(body)

Os decorators também anotam a função (`__openapi__`) — é daí que a
documentação Swagger (/docs) é gerada automaticamente.
"""
from __future__ import annotations

from functools import wraps

from flask import Response, jsonify, request
from pydantic import BaseModel, ValidationError

from app.errors import BadRequestError, unprocessable_from


def _parse(model: type[BaseModel], payload):
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        raise unprocessable_from(exc) from exc


def validate(*, body: type[BaseModel] | None = None, query: type[BaseModel] | None = None):
    """Valida corpo JSON e/ou query string com Pydantic (erro => HTTP 422)."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if body is not None:
                if not request.get_data(cache=True):
                    payload = {}
                else:
                    payload = request.get_json(force=True, silent=True)
                    if payload is None:
                        raise BadRequestError("O corpo da requisição não é um JSON válido.")
                kwargs["body"] = _parse(body, payload)
            if query is not None:
                params = {k: v for k, v in request.args.items() if v != ""}
                kwargs["query"] = _parse(query, params)
            return view(*args, **kwargs)

        meta = {**getattr(view, "__openapi__", {})}
        if body is not None:
            meta["body"] = body
        if query is not None:
            meta["query"] = query
        wrapper.__openapi__ = meta
        return wrapper

    return decorator


def _serialize(model: type[BaseModel], obj) -> dict:
    return model.model_validate(obj, from_attributes=True).model_dump(mode="json")


def responds(model: type[BaseModel] | None = None, *, status: int = 200, many: bool = False):
    """Serializa o retorno da rota (objeto ORM, dict ou lista) com o schema de saída."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            result = view(*args, **kwargs)
            if isinstance(result, Response):
                return result
            if status == 204 or model is None and result is None:
                return Response(status=status)
            if model is None:
                return jsonify(result), status
            payload = [_serialize(model, item) for item in result] if many else _serialize(model, result)
            return jsonify(payload), status

        wrapper.__openapi__ = {
            **getattr(view, "__openapi__", {}),
            "response": model,
            "many": many,
            "status": status,
        }
        return wrapper

    return decorator
