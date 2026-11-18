"""Application factory da API (Flask)."""
from __future__ import annotations

import logging

from flask import Flask

from app.config import get_config
from app.extensions import cors, db, migrate


def create_app(config_name: str | None = None) -> Flask:
    config = get_config(config_name)
    config.validate()

    app = Flask(__name__)
    app.config.from_object(config)
    app.config["ENV_NAME"] = (config_name or __import__("os").getenv("APP_ENV", "development")).lower()
    app.url_map.strict_slashes = False
    app.json.sort_keys = False
    app.json.ensure_ascii = False

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    # Extensões
    db.init_app(app)
    from app import models  # noqa: F401  (registra as tabelas no metadata)
    migrate.init_app(app, db)
    cors.init_app(app, resources={r"/*": {"origins": app.config["CORS_ORIGINS"]}})

    from app.database import enable_sqlite_foreign_keys
    enable_sqlite_foreign_keys()

    # HTTP
    from app.errors import register_error_handlers
    from app.api import register_blueprints
    from app.docs.openapi import register_docs
    from app.cli import register_cli

    register_error_handlers(app)
    register_blueprints(app)
    register_docs(app)
    register_cli(app)
    return app
