"""Gera a especificação OpenAPI 3 a partir das rotas Flask + decorators.

Nada precisa ser escrito à mão: ao criar uma rota com `@validate/@responds/@auth_required`
ela aparece automaticamente em /docs (Swagger UI) e em /openapi.json.
"""
from __future__ import annotations

import inspect
import re

from flask import Flask, jsonify

_CONVERTERS = {"int": {"type": "integer"}, "string": {"type": "string"}, "float": {"type": "number"}}

_ERRORS = {
    400: "Regra de negócio violada ou JSON inválido",
    401: "Autenticação ausente ou inválida",
    403: "Sem permissão",
    404: "Recurso não encontrado",
    409: "Conflito (ex.: CPF duplicado)",
    422: "Erro de validação dos dados",
}

_SWAGGER_HTML = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{title} - Documentação</title>
<link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css"></head>
<body><div id="swagger-ui"></div>
<script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>window.ui = SwaggerUIBundle({{url: "/openapi.json", dom_id: "#swagger-ui", persistAuthorization: true}});</script>
</body></html>"""


def _schema_ref(model, components: dict, mode: str) -> dict:
    schema = model.model_json_schema(ref_template="#/components/schemas/{model}", mode=mode)
    for name, definition in schema.pop("$defs", {}).items():
        components.setdefault(name, definition)
    components.setdefault(model.__name__, schema)
    return {"$ref": f"#/components/schemas/{model.__name__}"}


def _rule_to_path(rule) -> tuple[str, list[dict]]:
    params = []
    for arg, converter in rule._converters.items():
        kind = {"IntegerConverter": "int", "FloatConverter": "float"}.get(type(converter).__name__, "string")
        params.append({"name": arg, "in": "path", "required": True, "schema": _CONVERTERS[kind]})
    return re.sub(r"<(?:[^:>]+:)?([^>]+)>", r"{\1}", rule.rule), params


def build_spec(app: Flask) -> dict:
    components: dict = {}
    paths: dict = {}
    prefix = app.config["API_V1_STR"]

    for rule in app.url_map.iter_rules():
        if rule.endpoint == "static" or not (rule.rule.startswith(prefix) or rule.rule == "/"):
            continue
        view = app.view_functions[rule.endpoint]
        meta = getattr(view, "__openapi__", {})
        path, path_params = _rule_to_path(rule)
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            summary = (inspect.getdoc(view) or rule.endpoint).splitlines()[0]
            op: dict = {"summary": summary, "tags": [rule.endpoint.split(".")[0]], "parameters": list(path_params)}

            query = meta.get("query")
            if query is not None:
                schema = query.model_json_schema(ref_template="#/components/schemas/{model}")
                for name, definition in schema.pop("$defs", {}).items():
                    components.setdefault(name, definition)
                required = set(schema.get("required", []))
                for name, prop in schema.get("properties", {}).items():
                    prop = {k: v for k, v in prop.items() if k != "title"}
                    op["parameters"].append(
                        {"name": name, "in": "query", "required": name in required, "schema": prop}
                    )

            if meta.get("body") is not None:
                op["requestBody"] = {
                    "required": True,
                    "content": {"application/json": {"schema": _schema_ref(meta["body"], components, "validation")}},
                }

            status = str(meta.get("status", 200))
            response: dict = {"description": "Sucesso"}
            model = meta.get("response")
            if model is not None:
                ref = _schema_ref(model, components, "serialization")
                schema = {"type": "array", "items": ref} if meta.get("many") else ref
                response["content"] = {"application/json": {"schema": schema}}
            elif status == "200":
                response["content"] = {"application/json": {"schema": {"type": "object"}}}
            op["responses"] = {status: response}

            if meta.get("auth"):
                op["security"] = [{"bearerAuth": []}]
                roles = [r.value for r in meta.get("roles", ())]
                op["description"] = "Perfis permitidos: " + (", ".join(roles) if roles else "qualquer usuário autenticado") + "."
                op["responses"]["401"] = {"description": _ERRORS[401]}
                if roles:
                    op["responses"]["403"] = {"description": _ERRORS[403]}
            if path_params:
                op["responses"]["404"] = {"description": _ERRORS[404]}
            if meta.get("body") is not None or meta.get("query") is not None:
                op["responses"]["422"] = {"description": _ERRORS[422]}
            if method in ("POST", "PUT", "PATCH", "DELETE"):
                op["responses"].setdefault("400", {"description": _ERRORS[400]})
                op["responses"].setdefault("409", {"description": _ERRORS[409]})
            paths.setdefault(path, {})[method.lower()] = op

    return {
        "openapi": "3.1.0",
        "info": {
            "title": app.config["PROJECT_NAME"],
            "version": "2.0.0",
            "description": "API REST em Flask. Erros seguem o formato `{\"detail\": \"mensagem\"}`.",
        },
        "servers": [{"url": "/"}],
        "paths": dict(sorted(paths.items())),
        "components": {
            "schemas": components,
            "securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}},
        },
    }


def register_docs(app: Flask) -> None:
    if not app.config.get("ENABLE_DOCS", True):
        return

    @app.get("/openapi.json")
    def openapi_json():
        return jsonify(build_spec(app))

    @app.get("/docs")
    def swagger_ui():
        return _SWAGGER_HTML.format(title=app.config["PROJECT_NAME"]), 200, {"Content-Type": "text/html; charset=utf-8"}
