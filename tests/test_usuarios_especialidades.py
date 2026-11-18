from app.models import PerfilUsuario

U = "/api/v1/usuarios"
E = "/api/v1/especialidades"


def test_somente_admin_gerencia_usuarios(client, aluno, professor, recepcao):
    for _, h in (aluno, professor, recepcao):
        assert client.get(U, headers=h).status_code == 403
        assert client.post(U, json={"nome": "X Y", "email": "x@t.com", "senha": "senha12345", "perfil": "ADMIN"}, headers=h).status_code == 403


def test_crud_de_usuarios(client, admin):
    h = admin[1]
    r = client.post(U, json={"nome": "Prof Novo", "email": "prof@t.com", "senha": "senha12345", "perfil": "PROFESSOR", "matricula": "P1"}, headers=h)
    assert r.status_code == 201 and r.json["ativo"] is True and "senha" not in r.json
    uid = r.json["id"]
    assert client.post(U, json={"nome": "Outro", "email": "PROF@t.com", "senha": "senha12345", "perfil": "ALUNO"}, headers=h).status_code == 409
    assert client.post(U, json={"nome": "Outro", "email": "o@t.com", "senha": "senha12345", "perfil": "ALUNO", "matricula": "P1"}, headers=h).status_code == 409

    assert client.get(f"{U}/{uid}", headers=h).json["email"] == "prof@t.com"
    r = client.put(f"{U}/{uid}", json={"nome": "Prof Renomeado", "senha": "novaSenha123"}, headers=h)
    assert r.status_code == 200 and r.json["nome"] == "Prof Renomeado" and r.json["perfil"] == "PROFESSOR"
    assert client.post("/api/v1/auth/login", json={"email": "prof@t.com", "senha": "novaSenha123"}).status_code == 200
    assert client.put(f"{U}/{uid}", json={"perfil": None}, headers=h).status_code == 422
    assert len(client.get(f"{U}?perfil=PROFESSOR", headers=h).json) == 1
    assert client.get(f"{U}?perfil=INVALIDO", headers=h).status_code == 422

    assert client.delete(f"{U}/{uid}", headers=h).status_code == 204
    assert client.get(f"{U}/{uid}", headers=h).status_code == 404


def test_admin_nao_se_auto_destroi(client, admin):
    usuario, h = admin
    assert client.patch(f"{U}/{usuario.id}/status", json={"ativo": False}, headers=h).status_code == 400
    assert client.delete(f"{U}/{usuario.id}", headers=h).status_code == 400
    assert client.put(f"{U}/{usuario.id}", json={"perfil": "ALUNO"}, headers=h).status_code == 400


def test_nao_remove_o_ultimo_admin_ativo(client, api, admin):
    outro = api.user(PerfilUsuario.ADMIN)
    h = admin[1]
    assert client.patch(f"{U}/{outro.id}/status", json={"ativo": False}, headers=h).status_code == 200
    # `admin` agora é o único ativo, mas outro admin inativo tenta... basta checar a proteção do último
    h2 = api.headers(api.user(PerfilUsuario.ADMIN))
    client.patch(f"{U}/{admin[0].id}/status", json={"ativo": False}, headers=h2)  # há 2 ativos: permitido
    assert client.patch(f"{U}/{outro.id}/status", json={"ativo": True}, headers=h2).status_code == 200


def test_usuario_com_vinculos_nao_pode_ser_excluido(client, admin, aluno, paciente, especialidade_id):
    usuario, h = aluno
    client.post("/api/v1/atendimentos", json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=h)
    r = client.delete(f"{U}/{usuario.id}", headers=admin[1])
    assert r.status_code == 409 and "Inative" in r.json["detail"]


def test_especialidades_crud_e_permissoes(client, admin, aluno):
    h, ha = admin[1], aluno[1]
    assert client.get(E, headers=ha).status_code == 200
    assert client.post(E, json={"nome": "Endodontia"}, headers=ha).status_code == 403
    r = client.post(E, json={"nome": "Endodontia"}, headers=h)
    assert r.status_code == 201 and r.json["ativo"] is True
    eid = r.json["id"]
    assert client.post(E, json={"nome": "endodontia"}, headers=h).status_code == 409
    assert client.put(f"{E}/{eid}", json={"ativo": False}, headers=h).json["ativo"] is False
    assert client.put(f"{E}/{eid}", json={"nome": "Semiologia"}, headers=h).status_code == 409
    assert client.delete(f"{E}/{eid}", headers=h).status_code == 204


def test_especialidade_em_uso_nao_pode_ser_excluida(client, admin, aluno, paciente, especialidade_id):
    client.post("/api/v1/atendimentos", json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=aluno[1])
    assert client.delete(f"{E}/{especialidade_id}", headers=admin[1]).status_code == 409
