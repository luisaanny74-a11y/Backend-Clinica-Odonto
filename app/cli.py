"""Comandos de linha: `flask bootstrap`, `flask seed`, `flask create-admin`, `flask purge-tokens`.

(`flask db upgrade` e demais comandos de migração vêm do Flask-Migrate.)
"""
import click
from flask import Flask

from app import seeds
from app.models import PerfilUsuario, Usuario
from app.repositories.usuarios import TokenRevogadoRepository, UsuarioRepository
from app.security.passwords import hash_password
from app.database import commit


def register_cli(app: Flask) -> None:
    @app.cli.command("seed")
    @click.option("--test-users", is_flag=True, help="Cria contas locais de teste (nunca em produção).")
    def seed(test_users: bool):
        """Cria dados iniciais (idempotente): Semiologia, catálogos e prontuários faltantes."""
        click.echo(f"Especialidade Semiologia criada: {seeds.seed_initial_specialty()}")
        click.echo(f"Itens de catálogo criados: {seeds.seed_catalogs()}")
        click.echo(f"Prontuários legados criados: {seeds.ensure_patient_records()}")
        if test_users or app.config["SEED_TEST_USERS"]:
            if app.config.get("ENV_NAME") == "production":
                raise click.ClickException("Contas de teste não podem ser criadas em produção.")
            click.echo(f"Contas de teste criadas/sincronizadas: {seeds.seed_test_users()}")

    @app.cli.command("bootstrap")
    @click.option("--test-users/--no-test-users", default=None,
                  help="Cria as contas de teste (padrão: sim, exceto em produção).")
    def bootstrap_cmd(test_users):
        """Cria o banco, aplica as migrações e carrega os dados iniciais (idempotente)."""
        from app.bootstrap import bootstrap

        try:
            bootstrap(app, test_users=test_users, echo=click.echo)
        except RuntimeError as exc:
            raise click.ClickException(str(exc)) from exc

    @app.cli.command("create-admin")
    @click.option("--nome", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option(confirmation_prompt=True)
    def create_admin(nome: str, email: str, password: str):
        """Cria o primeiro administrador (necessário para ativar contas e criar usuários)."""
        from app.schemas.usuario import UsuarioCreate
        from pydantic import ValidationError

        try:
            data = UsuarioCreate(nome=nome, email=email, senha=password, perfil=PerfilUsuario.ADMIN)
        except ValidationError as exc:
            raise click.ClickException(
                "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
            )
        repo = UsuarioRepository()
        if repo.get_by_email(data.email):
            raise click.ClickException("E-mail já cadastrado.")
        repo.add(Usuario(nome=data.nome, email=data.email, senha_hash=hash_password(data.senha),
                         perfil=PerfilUsuario.ADMIN, ativo=True))
        commit()
        click.echo(f"Administrador {data.email} criado.")

    @app.cli.command("purge-tokens")
    def purge_tokens():
        """Remove da lista de revogação os tokens que já expiraram."""
        removed = TokenRevogadoRepository().purge_expired()
        commit()
        click.echo(f"Tokens expirados removidos: {removed}")
