"""Prepara o banco do zero (ou de uma instalação antiga) com um único comando.

    python -m flask --app run bootstrap

Passos (todos idempotentes — pode rodar quantas vezes quiser):
  1. cria o banco `MYSQL_DB` se ele não existir (somente MySQL/MariaDB);
  2. aplica as migrações (`flask db upgrade`); bancos antigos sem `alembic_version`
     recebem o carimbo da versão correta antes;
  3. garante todos os perfis (inclusive RECEPCAO e RESPONSAVEL_TECNICA) no ENUM de `usuarios.perfil`
     (bancos criados antes deles);
  4. cria Semiologia, catálogos e — fora de produção — as contas de teste.
"""
from __future__ import annotations

import logging

from flask import Flask
from flask_migrate import stamp, upgrade
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL, make_url

from app import seeds
from app.extensions import db
from app.models import PerfilUsuario

logger = logging.getLogger(__name__)


def ensure_database(app: Flask) -> bool:
    """Cria o banco no servidor MySQL se ainda não existir. Retorna True se criou."""
    url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])
    if not url.get_backend_name().startswith(("mysql", "mariadb")) or not url.database:
        return False
    name = url.database.replace("`", "")
    server_url = URL.create(url.drivername, url.username, url.password, url.host, url.port, query=url.query)
    engine = create_engine(server_url)  # sem `database`: o banco pode ainda não existir
    try:
        with engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM information_schema.schemata WHERE schema_name = :n"), {"n": name}
            ).first()
            if exists:
                return False
            conn.execute(text(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
            conn.commit()
            return True
    finally:
        engine.dispose()


def migrate_schema() -> str:
    """Aplica as migrações. Retorna uma descrição do que foi feito."""
    tables = set(inspect(db.engine).get_table_names())
    note = "migrações aplicadas"
    if "usuarios" in tables and "alembic_version" not in tables:
        # Banco criado antes das migrações (create_all, backup antigo...): carimba a versão certa.
        revision = "0002" if {"tokens_revogados", "recuperacoes_senha"} <= tables else "0001"
        note = f"banco existente carimbado na versão {revision}; migrações aplicadas"
    # O env.py do Alembic reconfigura o logging (raiz em WARN): preserva o da aplicação
    # para os logs (e-mails do modo console, erros) continuarem aparecendo.
    root = logging.getLogger()
    level, handlers = root.level, root.handlers[:]
    try:
        if note != "migrações aplicadas":
            stamp(revision=revision)
        upgrade()
    finally:
        root.setLevel(level)
        root.handlers[:] = handlers
    return note


def ensure_perfil_enum() -> bool:
    """Bancos criados antes de um perfil novo têm o ENUM sem ele (o cadastro falharia).

    Só acrescenta os valores que faltam, mantendo os que já existem. Retorna True se alterou.
    """
    if db.engine.dialect.name not in ("mysql", "mariadb"):
        return False
    row = db.session.execute(text("SHOW COLUMNS FROM usuarios LIKE 'perfil'")).first()
    if row is None:
        return False
    atual = str(row[1]).upper()
    if all(f"'{perfil.value}'" in atual for perfil in PerfilUsuario):
        return False
    valores = ",".join(f"'{perfil.value}'" for perfil in PerfilUsuario)
    db.session.execute(text(f"ALTER TABLE usuarios MODIFY COLUMN perfil ENUM({valores}) NOT NULL"))
    db.session.commit()
    return True


def bootstrap(app: Flask, *, test_users: bool | None = None, echo=print) -> None:
    """Executa todos os passos. `test_users=None` => cria contas de teste fora de produção."""
    production = app.config.get("ENV_NAME") == "production"
    if test_users is None:
        test_users = not production
    if test_users and production:
        raise RuntimeError("Contas de teste não podem ser criadas em produção.")

    with app.app_context():
        if ensure_database(app):
            echo("✔ Banco de dados criado.")
        echo(f"✔ Esquema: {migrate_schema()}.")
        if ensure_perfil_enum():
            echo("✔ Perfis novos adicionados ao ENUM de `usuarios.perfil`.")
        echo(f"✔ Especialidade Semiologia criada: {seeds.seed_initial_specialty()}")
        echo(f"✔ Itens de catálogo criados: {seeds.seed_catalogs()}")
        echo(f"✔ Prontuários legados criados: {seeds.ensure_patient_records()}")
        if test_users:
            echo(f"✔ Contas de teste criadas/sincronizadas: {seeds.seed_test_users()}")
