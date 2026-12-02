from app.integrations.mail import ConsoleMailer
from app.models import PerfilUsuario
from tests.conftest import SENHA

A = "/api/v1/auth"


def test_registro_cria_conta_inativa_ate_admin_ativar(client, admin):
    r = client.post(f"{A}/registro", json={"nome": "Novo Aluno", "email": "Novo@Teste.com", "senha": "senha12345"})
    assert r.status_code == 201
    assert r.json["perfil"] == "ALUNO" and r.json["ativo"] is False and r.json["email"] == "novo@teste.com"

    r = client.post(f"{A}/login", json={"email": "novo@teste.com", "senha": "senha12345"})
    assert r.status_code == 401 and "inativo" in r.json["detail"].lower()

    uid = r.json and client.get("/api/v1/usuarios?busca=novo@", headers=admin[1]).json[0]["id"]
    assert client.patch(f"/api/v1/usuarios/{uid}/status", json={"ativo": True}, headers=admin[1]).status_code == 200
    assert client.post(f"{A}/login", json={"email": "novo@teste.com", "senha": "senha12345"}).status_code == 200


def test_registro_nao_permite_escolher_perfil(client):
    r = client.post(f"{A}/registro", json={"nome": "Espertinho", "email": "e@teste.com", "senha": "senha12345", "perfil": "ADMIN"})
    assert r.status_code == 201 and r.json["perfil"] == "ALUNO"


def test_registro_validacoes_e_duplicidade(client, api):
    api.user(PerfilUsuario.ALUNO, email="dup@teste.com")
    assert client.post(f"{A}/registro", json={"nome": "X Y", "email": "dup@teste.com", "senha": "senha12345"}).status_code == 409
    r = client.post(f"{A}/registro", json={"nome": "X Y", "email": "invalido", "senha": "123"})
    assert r.status_code == 422
    campos = {e["campo"] for e in r.json["errors"]}
    assert {"email", "senha"} <= campos


def test_registro_desabilitado(app, client):
    app.config["SELF_REGISTRATION_ENABLED"] = False
    r = client.post(f"{A}/registro", json={"nome": "X Y", "email": "a@teste.com", "senha": "senha12345"})
    assert r.status_code == 403


def test_login_me_e_credenciais_invalidas(client, aluno):
    usuario, h = aluno
    me = client.get("/api/v1/usuarios/me", headers=h)
    assert me.status_code == 200 and me.json["email"] == usuario.email and "senha_hash" not in me.json
    r = client.post(f"{A}/login", json={"email": usuario.email, "senha": "errada123"})
    assert r.status_code == 401 and r.json == {"detail": "Credenciais inválidas."}
    assert client.post(f"{A}/login", json={"email": "ninguem@teste.com", "senha": "x"}).status_code == 401


def test_login_devolve_contrato_esperado_pelo_flutter(client, aluno):
    usuario, _ = aluno
    r = client.post(f"{A}/login", json={"email": usuario.email, "senha": SENHA}).json
    assert r["token_type"] == "bearer" and r["access_token"]
    assert set(r["usuario"]) >= {"id", "nome", "email", "matricula", "perfil", "ativo"}


def test_rotas_protegidas_exigem_token(client):
    r = client.get("/api/v1/usuarios/me")
    assert r.status_code == 401 and r.headers["WWW-Authenticate"] == "Bearer"
    assert client.get("/api/v1/usuarios/me", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_logout_revoga_o_token(client, aluno):
    _, h = aluno
    assert client.post(f"{A}/logout", headers=h).status_code == 200
    assert client.get("/api/v1/usuarios/me", headers=h).status_code == 401
    assert client.post(f"{A}/logout", headers=h).status_code == 401  # já revogado


def test_usuario_inativado_perde_acesso_imediatamente(client, admin, aluno):
    usuario, h = aluno
    client.patch(f"/api/v1/usuarios/{usuario.id}/status", json={"ativo": False}, headers=admin[1])
    assert client.get("/api/v1/usuarios/me", headers=h).status_code == 401


def test_recuperacao_de_senha_fluxo_completo(client, aluno):
    usuario, _ = aluno
    r = client.post(f"{A}/recuperar-senha", json={"email": usuario.email})
    assert r.status_code == 200
    mail = ConsoleMailer.outbox[-1]
    assert mail.to == usuario.email
    code = next(w for w in mail.text.split() if w.isdigit() and len(w) == 6)

    r = client.post(f"{A}/redefinir-senha", json={"email": usuario.email, "codigo": code, "nova_senha": "novaSenha123"})
    assert r.status_code == 200
    assert client.post(f"{A}/login", json={"email": usuario.email, "senha": SENHA}).status_code == 401
    assert client.post(f"{A}/login", json={"email": usuario.email, "senha": "novaSenha123"}).status_code == 200
    # código é de uso único
    r = client.post(f"{A}/redefinir-senha", json={"email": usuario.email, "codigo": code, "nova_senha": "outraSenha123"})
    assert r.status_code == 400


def test_recuperacao_nao_revela_emails_e_limita_tentativas(client, aluno):
    usuario, _ = aluno
    n = len(ConsoleMailer.outbox)
    r1 = client.post(f"{A}/recuperar-senha", json={"email": "naoexiste@sempreuninassau.com.br"})
    r2 = client.post(f"{A}/recuperar-senha", json={"email": usuario.email})
    assert r1.status_code == r2.status_code == 200 and r1.json == r2.json
    assert len(ConsoleMailer.outbox) == n + 1

    code = next(w for w in ConsoleMailer.outbox[-1].text.split() if w.isdigit() and len(w) == 6)
    errado = "000000" if code != "000000" else "111111"
    for _ in range(3):  # PASSWORD_RESET_MAX_ATTEMPTS = 3 no ambiente de teste
        assert client.post(f"{A}/redefinir-senha", json={"email": usuario.email, "codigo": errado, "nova_senha": "novaSenha123"}).status_code == 400
    # mesmo o código certo é recusado depois de esgotar as tentativas
    assert client.post(f"{A}/redefinir-senha", json={"email": usuario.email, "codigo": code, "nova_senha": "novaSenha123"}).status_code == 400


def test_recuperacao_respeita_intervalo_entre_pedidos(client, aluno):
    usuario, _ = aluno
    client.post(f"{A}/recuperar-senha", json={"email": usuario.email})
    n = len(ConsoleMailer.outbox)
    client.post(f"{A}/recuperar-senha", json={"email": usuario.email})
    assert len(ConsoleMailer.outbox) == n
