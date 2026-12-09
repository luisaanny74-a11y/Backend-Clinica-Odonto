"""Registro dos blueprints da API. Para criar um novo recurso: crie `v1/<recurso>.py`
com um `bp = Blueprint(...)` e adicione-o à lista abaixo."""
from flask import Flask, jsonify
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from app.errors import describe_db_error
from app.extensions import db
from app.models import Usuario
from app.api.v1 import (
    alunos, atendimentos, auth, catalogos, dashboard, especialidades, documentos, fichas, odontograma, pacientes, usuarios,
)

_BLUEPRINTS = (
    auth, usuarios, alunos, pacientes, especialidades, atendimentos, fichas, odontograma, documentos, catalogos, dashboard,
)


def register_blueprints(app: Flask) -> None:
    prefix = app.config["API_V1_STR"]
    for module in _BLUEPRINTS:
        app.register_blueprint(module.bp, url_prefix=prefix + (module.bp.url_prefix or ""))

    @app.get("/")
    def root():
        """Health check."""
        return jsonify({"status": "online", "system": "Prontuário Odontológico - Backend API"})

    @app.get("/health")
    def health():
        """Confere a conexão com o banco e se as tabelas existem (usado pelos scripts de teste)."""
        try:
            usuarios = db.session.scalar(select(func.count(Usuario.id)))
        except SQLAlchemyError as exc:
            db.session.rollback()
            detail = describe_db_error(exc, verbose=app.config.get("ENV_NAME") != "production")
            return jsonify({"status": "degradado", "database": "erro", "detail": detail}), 503
        return jsonify({"status": "online", "database": "ok", "usuarios": usuarios})
