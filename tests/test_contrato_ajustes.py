"""Ajustes do contrato com o app: sexo, comentário ao aprovar, um rascunho por paciente,
troca de especialidade e situação da conta do aluno."""
import pytest

from app.models import PerfilUsuario

A, F, P, E = "/api/v1/atendimentos", "/api/v1/fichas", "/api/v1/pacientes", "/api/v1/especialidades"


@pytest.fixture()
def nova(client, aluno, paciente, especialidade_id):
    """Cria atendimento + ficha de semiologia do aluno e devolve a resposta da ficha."""
    def _nova(headers=None):
        h = headers or aluno[1]
        corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}
        aid = client.post(A, json=corpo, headers=h).json["id"]
        return aid, client.post(f"{A}/{aid}/fichas/semiologia", headers=h)
    return _nova


# --- 2.1 sexo ---------------------------------------------------------------------
def test_sexo_aceita_so_feminino_e_masculino(client, aluno):
    h = aluno[1]
    for sexo in ("Feminino", "Masculino", None, ""):
        r = client.post(P, json={"nome_completo": "Paciente Teste", "sexo": sexo}, headers=h)
        assert r.status_code == 201, (sexo, r.json)
    r = client.post(P, json={"nome_completo": "Paciente Teste", "sexo": "fem"}, headers=h)
    assert r.status_code == 422
    assert r.json["errors"][0] == {"campo": "sexo", "mensagem": "Escolha Feminino ou Masculino."}


def test_sexo_antigo_reenviado_sem_mudar_nao_e_recusado(client, app, aluno, paciente):
    from app.extensions import db
    from app.models import Paciente

    with app.app_context():
        db.session.get(Paciente, paciente["paciente_id"]).sexo = "F"
        db.session.commit()
    url, h = f"{P}/{paciente['paciente_id']}", aluno[1]
    assert client.put(url, json={"nome_completo": "Maria Oliveira", "sexo": "F"}, headers=h).status_code == 200
    r = client.put(url, json={"nome_completo": "Maria Oliveira", "sexo": "fem"}, headers=h)
    assert r.status_code == 422
    assert client.put(url, json={"nome_completo": "Maria Oliveira", "sexo": "Feminino"}, headers=h).status_code == 200


def test_outro_antigo_continua_valendo_mas_nao_se_escolhe_mais(client, app, aluno, paciente):
    from app.extensions import db
    from app.models import Paciente

    with app.app_context():
        db.session.get(Paciente, paciente["paciente_id"]).sexo = "Outro"
        db.session.commit()
    url, h = f"{P}/{paciente['paciente_id']}", aluno[1]
    assert client.put(url, json={"nome_completo": "Maria Oliveira", "sexo": "Outro"}, headers=h).status_code == 200
    assert client.get(url, headers=h).json["sexo"] == "Outro"
    assert client.post(P, json={"nome_completo": "Paciente Novo", "sexo": "Outro"}, headers=h).status_code == 422


# --- 2.3 comentário ao aprovar ------------------------------------------------------
def test_comentario_da_aprovacao_so_para_quem_pode(client, api, aluno, professor, admin, nova, paciente):
    aid, r = nova()
    fid = r.json["id"]
    assert client.patch(f"{F}/{fid}/submeter", headers=aluno[1]).status_code == 200
    corpo = {"decisao": "APROVADA", "observacao": "Boa anamnese."}
    assert client.post(f"{F}/{fid}/aprovacoes", json=corpo, headers=professor[1]).status_code == 200
    colega = api.as_(PerfilUsuario.ALUNO)[1]
    for h in (aluno[1], professor[1], admin[1]):
        assert client.get(f"{F}/{fid}", headers=h).json["ultima_decisao"]["observacao"] == "Boa anamnese."
    assert client.get(f"{F}/{fid}", headers=colega).json["ultima_decisao"]["observacao"] is None
    url = f"{P}/{paciente['paciente_id']}/prontuario"
    assert client.get(url, headers=colega).json["atendimentos"][0]["ultima_decisao"]["observacao"] is None
    assert client.get(url, headers=aluno[1]).json["atendimentos"][0]["ultima_decisao"]["observacao"] == "Boa anamnese."


# --- 3.1 um rascunho por aluno e paciente --------------------------------------------
def test_segundo_rascunho_do_mesmo_paciente_e_recusado(client, aluno, nova):
    aid, r = nova()
    assert r.status_code == 201
    _, segundo = nova()
    assert segundo.status_code == 409
    assert segundo.json["detail"].startswith("Você já tem um rascunho de Semiologia")
    assert segundo.json["codigo"] == "RASCUNHO_EXISTENTE"
    assert segundo.json["atendimento_id"] == aid and segundo.json["ficha_id"] == r.json["id"]


def test_rascunho_so_conta_para_o_mesmo_aluno_e_status_rascunho(client, api, aluno, professor, nova):
    _, r = nova()
    fid = r.json["id"]
    assert nova(api.as_(PerfilUsuario.ALUNO)[1])[1].status_code == 201   # outro aluno pode
    assert client.patch(f"{F}/{fid}/submeter", headers=aluno[1]).status_code == 200
    assert nova()[1].status_code == 201                                   # a anterior já foi enviada


def test_cancelar_envio_nao_cria_segundo_rascunho(client, aluno, nova):
    _, r = nova()
    fid = r.json["id"]
    assert client.patch(f"{F}/{fid}/submeter", headers=aluno[1]).status_code == 200
    assert nova()[1].status_code == 201
    r = client.patch(f"{F}/{fid}/cancelar-envio", headers=aluno[1])
    assert r.status_code == 409
    assert r.json["detail"].startswith("Você já tem outro rascunho de Semiologia")
    assert client.get(f"{F}/{fid}", headers=aluno[1]).json["status"] == "AGUARDANDO_APROVACAO"


# --- 3.2 troca de especialidade -------------------------------------------------------
def test_especialidade_so_muda_antes_do_envio(client, admin, aluno, nova):
    outra = client.post(E, json={"nome": "Endodontia"}, headers=admin[1])
    assert outra.status_code == 201, outra.json
    aid, r = nova()
    fid, url = r.json["id"], f"{A}/{aid}"
    assert client.put(url, json={"especialidade_id": outra.json["id"]}, headers=aluno[1]).status_code == 200
    assert client.patch(f"{F}/{fid}/submeter", headers=aluno[1]).status_code == 200
    r = client.put(url, json={"especialidade_id": 1}, headers=aluno[1])
    assert r.status_code == 409
    assert r.json["detail"] == "A especialidade não pode ser trocada depois que a ficha foi enviada para revisão."
    # reenviar a mesma especialidade não muda nada: continua permitido
    assert client.put(url, json={"especialidade_id": outra.json["id"]}, headers=aluno[1]).status_code == 200


# --- 4.1 situação da conta do aluno ---------------------------------------------------
def test_situacao_da_conta_do_aluno(client, api, app, aluno, professor, admin, nova, paciente):
    from app.extensions import db
    from app.models import Usuario

    aid, r = nova()
    fid = r.json["id"]
    assert client.patch(f"{F}/{fid}/submeter", headers=aluno[1]).status_code == 200
    client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "APROVADA"}, headers=professor[1])
    with app.app_context():
        db.session.get(Usuario, aluno[0].id).ativo = False
        db.session.commit()
    assert client.get(f"{F}/{fid}", headers=professor[1]).json["aluno"]["ativo"] is False
    assert client.get(f"{A}/{aid}", headers=professor[1]).json["aluno_ativo"] is False
    url = f"{P}/{paciente['paciente_id']}/prontuario"
    assert client.get(url, headers=admin[1]).json["atendimentos"][0]["aluno_ativo"] is False
    colega = api.as_(PerfilUsuario.ALUNO)[1]
    assert client.get(f"{F}/{fid}", headers=colega).json["aluno"]["ativo"] is None
    assert client.get(url, headers=colega).json["atendimentos"][0]["aluno_ativo"] is None
