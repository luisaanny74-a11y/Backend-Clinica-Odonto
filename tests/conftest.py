from types import SimpleNamespace

import pytest

from app import create_app, seeds
from app.extensions import db
from app.integrations.mail import ConsoleMailer
from app.models import PerfilUsuario, Usuario
from app.security.passwords import hash_password

SENHA = "senha12345"


@pytest.fixture()
def app():
    app = create_app("testing")
    # Preparação do banco fora do contexto das requisições: cada request do
    # test client abre o próprio app context (e a própria sessão), como em produção.
    with app.app_context():
        db.drop_all()
        db.create_all()
        seeds.seed_initial_specialty()
        seeds.seed_catalogs()
    ConsoleMailer.outbox.clear()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


class Api:
    """Pequeno ajudante para os testes: cria usuários e faz login."""

    def __init__(self, client, app):
        self.client = client
        self.app = app
        self._n = 0

    def user(self, perfil: PerfilUsuario, *, ativo=True, email=None, senha=SENHA):
        """Cria um usuário direto no banco e devolve um objeto simples (id, email, perfil)."""
        self._n += 1
        with self.app.app_context():
            usuario = Usuario(
                nome=f"{perfil.value.title()} {self._n}",
                email=email or f"{perfil.value.lower()}{self._n}@sempreuninassau.com.br",
                senha_hash=hash_password(senha),
                matricula=f"M{perfil.value[:3]}{self._n}",
                perfil=perfil,
                ativo=ativo,
            )
            db.session.add(usuario)
            db.session.commit()
            return SimpleNamespace(id=usuario.id, email=usuario.email, perfil=perfil)

    def headers(self, usuario, senha=SENHA) -> dict:
        r = self.client.post("/api/v1/auth/login", json={"email": usuario.email, "senha": senha})
        assert r.status_code == 200, r.json
        return {"Authorization": f"Bearer {r.json['access_token']}"}

    def as_(self, perfil: PerfilUsuario):
        usuario = self.user(perfil)
        return usuario, self.headers(usuario)


@pytest.fixture()
def api(client, app):
    return Api(client, app)


@pytest.fixture()
def admin(api):
    return api.as_(PerfilUsuario.ADMIN)


@pytest.fixture()
def aluno(api):
    return api.as_(PerfilUsuario.ALUNO)


@pytest.fixture()
def professor(api):
    return api.as_(PerfilUsuario.PROFESSOR)


@pytest.fixture()
def recepcao(api):
    return api.as_(PerfilUsuario.RECEPCAO)


@pytest.fixture()
def paciente(client, aluno):
    _, h = aluno
    r = client.post("/api/v1/pacientes", json={"nome_completo": "Maria Oliveira", "cpf": "12345678901"}, headers=h)
    assert r.status_code == 201, r.json
    return r.json


@pytest.fixture()
def especialidade_id(client, aluno):
    r = client.get("/api/v1/especialidades", headers=aluno[1])
    return r.json[0]["id"]
