"""Perfil Responsável Técnica (gestora): revisa fichas, cuida de pacientes e das contas da Recepção."""
import pytest

from app.models import PerfilUsuario

A, F, P, U = "/api/v1/atendimentos", "/api/v1/fichas", "/api/v1/pacientes", "/api/v1/usuarios"
RT = PerfilUsuario.RESPONSAVEL_TECNICA


@pytest.fixture()
def rt(api):
    return api.as_(RT)


@pytest.fixture()
def ficha(client, aluno, paciente, especialidade_id):
    """Ficha de semiologia do aluno, ainda em rascunho."""
    corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}
    aid = client.post(A, json=corpo, headers=aluno[1]).json["id"]
    return client.post(f"{A}/{aid}/fichas/semiologia", headers=aluno[1]).json["id"]


def test_admin_cria_a_conta_e_ela_consegue_entrar(client, api, admin):
    corpo = {"nome": "Gestora Teste", "email": "gestora@uninassau.edu.br", "senha": "senha12345", "perfil": "RESPONSAVEL_TECNICA"}
    r = client.post(U, json=corpo, headers=admin[1])
    assert r.status_code == 201 and r.json["perfil"] == "RESPONSAVEL_TECNICA"
    login = client.post("/api/v1/auth/login", json={"email": corpo["email"], "senha": corpo["senha"]})
    assert login.status_code == 200
    assert login.json["usuario"]["perfil"] == "RESPONSAVEL_TECNICA"


# --- revisão de fichas ---------------------------------------------------------------
def test_rt_revisa_como_o_professor(client, aluno, rt, ficha):
    assert client.patch(f"{F}/{ficha}/submeter", headers=aluno[1]).status_code == 200
    fila = client.get(f"{F}?status=AGUARDANDO_APROVACAO", headers=rt[1])
    assert fila.status_code == 200 and [f["id"] for f in fila.json] == [ficha]
    r = client.post(f"{F}/{ficha}/aprovacoes", json={"decisao": "APROVADA", "observacao": "Ok"}, headers=rt[1])
    assert r.status_code == 200 and r.json["novo_status"] == "APROVADA"
    assert client.patch(f"{F}/{ficha}/reabrir", json={"motivo": "Erro no diagnóstico"}, headers=rt[1]).status_code == 200
    hist = client.get(f"{F}/{ficha}/aprovacoes", headers=aluno[1]).json
    assert [a["professor_perfil"] for a in hist] == ["RESPONSAVEL_TECNICA", "RESPONSAVEL_TECNICA"]


def test_rt_nao_ve_rascunhos(client, aluno, rt, ficha, paciente):
    assert client.get(f"{F}?status=RASCUNHO", headers=rt[1]).json == []
    assert client.get(f"{F}/{ficha}", headers=rt[1]).status_code == 404
    assert client.get(f"{A}?status=RASCUNHO", headers=rt[1]).json == []
    prontuario = client.get(f"{P}/{paciente['paciente_id']}/prontuario", headers=rt[1])
    assert prontuario.status_code == 200 and prontuario.json["atendimentos"] == []
    assert client.patch(f"{F}/{ficha}/submeter", headers=aluno[1]).status_code == 200
    assert client.get(f"{F}/{ficha}", headers=rt[1]).status_code == 200


def test_rt_nao_cria_nem_edita_fichas(client, rt, paciente, especialidade_id, ficha):
    corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}
    assert client.post(A, json=corpo, headers=rt[1]).status_code == 403
    assert client.patch(f"{F}/{ficha}", json={"diagnostico": "x"}, headers=rt[1]).status_code in (403, 404)


# --- pacientes -------------------------------------------------------------------------
def test_rt_cadastra_edita_e_exclui_paciente(client, rt):
    r = client.post(P, json={"nome_completo": "Paciente da Gestora"}, headers=rt[1])
    assert r.status_code == 201
    pid = r.json["paciente_id"]
    assert client.put(f"{P}/{pid}", json={"nome_completo": "Paciente Editado"}, headers=rt[1]).status_code == 200
    assert client.delete(f"{P}/{pid}", headers=rt[1]).status_code == 204


def test_recepcao_cadastra_mas_nao_exclui(client, recepcao):
    r = client.post(P, json={"nome_completo": "Paciente da Recepção"}, headers=recepcao[1])
    assert r.status_code == 201
    assert client.delete(f"{P}/{r.json['paciente_id']}", headers=recepcao[1]).status_code == 403


def test_rt_le_o_prontuario(client, rt, paciente):
    assert client.get(f"{P}/{paciente['paciente_id']}/prontuario", headers=rt[1]).status_code == 200


# --- alunos ativos -----------------------------------------------------------------------
def test_lista_de_alunos_ativos(client, api, admin, aluno, professor, rt, recepcao):
    api.user(PerfilUsuario.ALUNO, ativo=False)
    for h in (rt[1], professor[1], admin[1]):
        r = client.get("/api/v1/alunos?ativo=true", headers=h)
        assert r.status_code == 200
        assert [a["id"] for a in r.json] == [aluno[0].id]
        assert set(r.json[0]) == {"id", "nome", "matricula", "email"}
    assert client.get("/api/v1/alunos", headers=rt[1]).status_code == 200
    assert client.get("/api/v1/alunos?ativo=false", headers=rt[1]).status_code == 422
    for h in (aluno[1], recepcao[1]):
        assert client.get("/api/v1/alunos", headers=h).status_code == 403


# --- contas da Recepção ----------------------------------------------------------------------
def test_rt_so_consulta_e_cria_contas_da_recepcao(client, rt, recepcao, aluno):
    r = client.get(f"{U}?perfil=RECEPCAO", headers=rt[1])
    assert r.status_code == 200 and [u["id"] for u in r.json] == [recepcao[0].id]
    for url in (U, f"{U}?perfil=ALUNO", f"{U}?perfil=ADMIN"):
        assert client.get(url, headers=rt[1]).status_code == 403

    novo = {"nome": "Nova Recepção", "email": "nova.recepcao@uninassau.edu.br", "senha": "senha12345", "perfil": "RECEPCAO"}
    criada = client.post(U, json=novo, headers=rt[1])
    assert criada.status_code == 201 and criada.json["ativo"] is True
    for perfil in ("ALUNO", "PROFESSOR", "ADMIN", "RESPONSAVEL_TECNICA"):
        outro = {**novo, "email": f"{perfil.lower()}@uninassau.edu.br", "perfil": perfil}
        assert client.post(U, json=outro, headers=rt[1]).status_code == 403


def test_rt_nao_edita_inativa_nem_exclui_contas(client, rt, recepcao):
    uid = recepcao[0].id
    assert client.get(f"{U}/{uid}", headers=rt[1]).status_code == 403
    assert client.put(f"{U}/{uid}", json={"nome": "Outro Nome"}, headers=rt[1]).status_code == 403
    assert client.patch(f"{U}/{uid}/status", json={"ativo": False}, headers=rt[1]).status_code == 403
    assert client.delete(f"{U}/{uid}", headers=rt[1]).status_code == 403
    assert client.post(f"{U}/convites", json={"nome": "Aluno X", "email": "x@uninassau.edu.br", "perfil": "ALUNO"},
                       headers=rt[1]).status_code == 403


def test_demais_perfis_continuam_sem_acesso_a_usuarios(client, aluno, professor, recepcao):
    for h in (aluno[1], professor[1], recepcao[1]):
        assert client.get(f"{U}?perfil=RECEPCAO", headers=h).status_code == 403


# --- dashboard ----------------------------------------------------------------------------------
def test_dashboard_so_da_coordenacao_e_inclui_a_rt(client, admin, professor, rt):
    r = client.get("/api/v1/dashboard/coordenacao", headers=admin[1])
    assert r.status_code == 200
    por_id = {p["id"]: p for p in r.json["professores"]}
    assert por_id[professor[0].id]["perfil"] == "PROFESSOR"
    assert por_id[rt[0].id]["perfil"] == "RESPONSAVEL_TECNICA"
    assert client.get("/api/v1/dashboard/coordenacao", headers=rt[1]).status_code == 403


def test_decisao_da_rt_conta_nas_avaliacoes(client, aluno, admin, rt, ficha):
    client.patch(f"{F}/{ficha}/submeter", headers=aluno[1])
    client.post(f"{F}/{ficha}/aprovacoes", json={"decisao": "APROVADA"}, headers=rt[1])
    por_id = {p["id"]: p for p in client.get("/api/v1/dashboard/coordenacao", headers=admin[1]).json["professores"]}
    assert por_id[rt[0].id]["fichas_aprovadas"] == 1
