import pytest

A = "/api/v1/atendimentos"
F = "/api/v1/fichas"


@pytest.fixture()
def atendimento(client, aluno, paciente, especialidade_id):
    r = client.post(A, json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=aluno[1])
    assert r.status_code == 201, r.json
    return r.json


@pytest.fixture()
def ficha(client, aluno, atendimento):
    r = client.post(f"{A}/{atendimento['id']}/fichas/semiologia", headers=aluno[1])
    assert r.status_code == 201, r.json
    return r.json


def test_atendimento_usa_aluno_do_token_e_valida_referencias(client, aluno, paciente, especialidade_id, professor):
    h = aluno[1]
    r = client.post(A, json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id, "aluno_id": 999}, headers=h)
    assert r.status_code == 201 and r.json["aluno_id"] == aluno[0].id and r.json["finalizado_em"] is None
    assert client.post(A, json={"prontuario_id": 9999, "especialidade_id": especialidade_id}, headers=h).status_code == 404
    assert client.post(A, json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": 9999}, headers=h).status_code == 404
    assert client.post(A, json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=professor[1]).status_code == 403
    assert client.post(A, json={"prontuario_id": paciente["prontuario_id"]}, headers=h).status_code == 422


def test_especialidade_inativa_nao_inicia_atendimento(client, admin, aluno, paciente, especialidade_id):
    client.put(f"/api/v1/especialidades/{especialidade_id}", json={"ativo": False}, headers=admin[1])
    r = client.post(A, json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=aluno[1])
    assert r.status_code == 400


def test_meus_atendimentos_e_visibilidade(client, api, aluno, atendimento, ficha, professor, recepcao):
    h = aluno[1]
    assert [a["id"] for a in client.get(f"{A}/meus", headers=h).json] == [atendimento["id"]]
    assert client.get(f"{A}/meus?status=RASCUNHO", headers=h).json != []
    assert client.get(f"{A}/meus?status=CORRECAO_SOLICITADA", headers=h).json == []
    outro = api.headers(api.user(__import__("app.models", fromlist=["PerfilUsuario"]).PerfilUsuario.ALUNO))
    assert client.get(f"{A}/meus", headers=outro).json == []
    assert client.get(f"{A}/{atendimento['id']}", headers=outro).status_code == 403
    # rascunho é só do aluno
    assert client.get(f"{A}/{atendimento['id']}", headers=professor[1]).status_code == 404
    assert client.get(f"{A}/{atendimento['id']}", headers=recepcao[1]).status_code == 403
    assert client.get(A, headers=professor[1]).status_code == 200 and client.get(A, headers=h).status_code == 403


def test_ciclo_completo_da_ficha(client, aluno, professor, ficha):
    h, hp, fid = aluno[1], professor[1], ficha["id"]
    assert ficha["status"] == "RASCUNHO" and ficha["versao"] == 1

    r = client.patch(
        f"{F}/{fid}",
        json={
            "queixa_principal": "Dor no 36",
            "medicamentos_alergias": "Dipirona; alergia a látex.",
            "habitos_historia_odontologica": "Escova duas vezes ao dia.",
            "necessita_encaminhamento": False,
        },
        headers=h,
    )
    assert r.status_code == 200
    assert r.json["semiologia"]["queixa_principal"] == "Dor no 36"
    assert r.json["semiologia"]["medicamentos_alergias"] == "Dipirona; alergia a látex."
    assert r.json["semiologia"]["habitos_historia_odontologica"] == "Escova duas vezes ao dia."
    # patch parcial preserva o que já existia
    r = client.patch(f"{F}/{fid}", json={"diagnostico": "Pulpite"}, headers=h)
    assert r.json["semiologia"]["queixa_principal"] == "Dor no 36" and r.json["semiologia"]["diagnostico"] == "Pulpite"
    assert client.get(f"{F}/{fid}", headers=hp).status_code == 404
    assert client.patch(f"{F}/{fid}", json={"especialidade_encaminhamento_id": 9999}, headers=h).status_code == 422

    # professor ainda não vê pendências
    assert client.get(f"{F}?status=AGUARDANDO_APROVACAO", headers=hp).json == []
    # antes do envio, a ficha não existe para o professor
    assert client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "APROVADA"}, headers=hp).status_code == 404

    r = client.patch(f"{F}/{fid}/submeter", headers=h)
    assert r.status_code == 200 and r.json == {"id": fid, "status": "AGUARDANDO_APROVACAO"}
    revisao = client.get(f"{F}/{fid}", headers=hp).json["semiologia"]
    assert revisao["medicamentos_alergias"] == "Dipirona; alergia a látex."
    assert revisao["habitos_historia_odontologica"] == "Escova duas vezes ao dia."
    # bloqueada para edição e para novo envio
    assert client.patch(f"{F}/{fid}", json={"diagnostico": "x"}, headers=h).status_code == 400
    assert client.patch(f"{F}/{fid}/submeter", headers=h).status_code == 400
    assert [x["id"] for x in client.get(f"{F}?status=AGUARDANDO_APROVACAO", headers=hp).json] == [fid]

    # correção exige observação
    assert client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "CORRECAO_SOLICITADA"}, headers=hp).status_code == 422
    r = client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "CORRECAO_SOLICITADA", "observacao": "Detalhar a HDA"}, headers=hp)
    assert r.status_code == 200 and r.json == {"message": "Decisão registrada com sucesso.", "novo_status": "CORRECAO_SOLICITADA"}

    # aluno lê a observação, edita de novo e reenvia (nova versão)
    obs = client.get(f"{F}/{fid}/aprovacoes", headers=h).json
    assert obs[0]["observacao"] == "Detalhar a HDA" and obs[0]["decisao"] == "CORRECAO_SOLICITADA"
    assert client.patch(f"{F}/{fid}", json={"historia_doenca_atual": "Dor há 5 dias"}, headers=h).status_code == 200
    assert client.patch(f"{F}/{fid}/submeter", headers=h).status_code == 200
    assert client.get(f"{F}/{fid}", headers=h).json["versao"] == 2

    assert client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "APROVADA"}, headers=hp).json["novo_status"] == "APROVADA"
    got = client.get(f"{F}/{fid}", headers=h).json
    assert got["status"] == "APROVADA" and got["aprovada_em"]
    # aprovada = finalizada
    assert client.patch(f"{F}/{fid}", json={"diagnostico": "x"}, headers=h).status_code == 400
    assert client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "APROVADA"}, headers=hp).status_code == 400
    assert client.delete(f"{F}/{fid}", headers=h).status_code == 400

    hist = client.get(f"{F}/{fid}/historico", headers=hp).json
    assert [(x["status_anterior"], x["status_novo"]) for x in hist] == [
        (None, "RASCUNHO"), ("RASCUNHO", "AGUARDANDO_APROVACAO"),
        ("AGUARDANDO_APROVACAO", "CORRECAO_SOLICITADA"), ("CORRECAO_SOLICITADA", "AGUARDANDO_APROVACAO"),
        ("AGUARDANDO_APROVACAO", "APROVADA"),
    ]


def test_autorizacao_da_ficha(client, api, aluno, professor, recepcao, ficha):
    from app.models import PerfilUsuario
    fid = ficha["id"]
    outro = api.headers(api.user(PerfilUsuario.ALUNO))
    assert client.get(f"{F}/{fid}", headers=outro).status_code == 403
    assert client.patch(f"{F}/{fid}", json={"diagnostico": "x"}, headers=outro).status_code == 403
    assert client.patch(f"{F}/{fid}/submeter", headers=outro).status_code == 403
    assert client.get(f"{F}/{fid}", headers=recepcao[1]).status_code == 403
    assert client.patch(f"{F}/{fid}", json={"diagnostico": "x"}, headers=professor[1]).status_code == 403
    assert client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "APROVADA"}, headers=aluno[1]).status_code == 403
    assert client.get(F, headers=aluno[1]).status_code == 403
    assert client.get(f"{F}/999", headers=aluno[1]).status_code == 404


def test_excluir_ficha_apenas_rascunho_e_atendimento_com_ficha_bloqueia(client, aluno, atendimento, ficha):
    h = aluno[1]
    # atendimento com ficha não pode ser excluído diretamente
    assert client.delete(f"{A}/{atendimento['id']}", headers=h).status_code == 409
    assert client.delete(f"{F}/{ficha['id']}", headers=h).status_code == 204
    assert client.get(f"{F}/{ficha['id']}", headers=h).status_code == 404
    # era a única ficha: o atendimento é removido junto (regra de FichaService.delete,
    # e o app avisa o aluno disso antes de excluir)
    assert client.get(f"{A}/{atendimento['id']}", headers=h).status_code == 404


def test_finalizar_atendimento_vira_somente_leitura(client, aluno, atendimento):
    h, aid = aluno[1], atendimento["id"]
    r = client.patch(f"{A}/{aid}/finalizar", headers=h)
    assert r.status_code == 200 and r.json["finalizado_em"]
    assert client.patch(f"{A}/{aid}/finalizar", headers=h).status_code == 400
    assert client.post(f"{A}/{aid}/fichas/semiologia", headers=h).status_code == 400
    assert client.post(f"{A}/{aid}/sinais-vitais", json={"pulso": 70}, headers=h).status_code == 400
    assert client.post(f"{A}/{aid}/odontograma/registros", json={"numero_dente": 11, "face": "OCLUSAL", "condicao_id": 1}, headers=h).status_code == 400


def test_sinais_vitais_crud_e_validacoes(client, aluno, professor, atendimento):
    h, aid = aluno[1], atendimento["id"]
    r = client.post(f"{A}/{aid}/sinais-vitais", json={"pressao_sistolica": 120, "pressao_diastolica": 80, "pulso": 72,
                    "temperatura": 36.5, "peso": 68.5, "altura": 1.65, "glicemia": 95}, headers=h)
    assert r.status_code == 201 and r.json["temperatura"] == 36.5 and r.json["registrado_por"] == aluno[0].id
    sid = r.json["id"]
    assert client.post(f"{A}/{aid}/sinais-vitais", json={}, headers=h).status_code == 422
    assert client.post(f"{A}/{aid}/sinais-vitais", json={"altura": 165}, headers=h).status_code == 422      # metros, não cm
    assert client.post(f"{A}/{aid}/sinais-vitais", json={"pressao_sistolica": 70, "pressao_diastolica": 90}, headers=h).status_code == 422
    assert client.put(f"{A}/{aid}/sinais-vitais/{sid}", json={"pressao_diastolica": 150}, headers=h).status_code == 422
    assert client.put(f"{A}/{aid}/sinais-vitais/{sid}", json={"pulso": 80}, headers=h).json["pulso"] == 80
    assert len(client.get(f"{A}/{aid}/sinais-vitais", headers=h).json) == 1
    assert client.post(f"{A}/{aid}/sinais-vitais", json={"pulso": 70}, headers=professor[1]).status_code == 403
    assert client.delete(f"{A}/{aid}/sinais-vitais/{sid}", headers=h).status_code == 204
    assert client.get(f"{A}/{aid}/sinais-vitais/{sid}", headers=h).status_code == 404


def test_odontograma(client, aluno, professor, atendimento, paciente):
    h, aid, pr = aluno[1], atendimento["id"], paciente["prontuario_id"]
    vazio = client.get(f"/api/v1/prontuarios/{pr}/odontograma", headers=h)
    assert vazio.status_code == 200 and vazio.json["registros"] == [] and vazio.json["id"] is None
    assert client.get("/api/v1/prontuarios/999/odontograma", headers=h).status_code == 404

    cond = client.get("/api/v1/condicoes-odontologicas", headers=h).json
    assert cond
    body = {"numero_dente": 36, "face": "OCLUSAL", "condicao_id": cond[0]["id"], "observacao": "mancha"}
    r = client.post(f"{A}/{aid}/odontograma/registros", json=body, headers=h)
    assert r.status_code == 201 and r.json["registrado_por"] == aluno[0].id
    rid = r.json["id"]
    assert client.post(f"{A}/{aid}/odontograma/registros", json={**body, "numero_dente": 19}, headers=h).status_code == 422
    assert client.post(f"{A}/{aid}/odontograma/registros", json={**body, "face": "TOPO"}, headers=h).status_code == 422
    assert client.post(f"{A}/{aid}/odontograma/registros", json={**body, "condicao_id": 9999}, headers=h).status_code == 404
    assert client.post(f"{A}/{aid}/odontograma/registros", json=body, headers=professor[1]).status_code == 403

    r = client.put(f"{A}/{aid}/odontograma/registros/{rid}", json={"face": "MESIAL"}, headers=h)
    assert r.status_code == 200 and r.json["face"] == "MESIAL" and r.json["numero_dente"] == 36
    odo = client.get(f"/api/v1/prontuarios/{pr}/odontograma", headers=h).json
    assert odo["id"] and len(odo["registros"]) == 1
    assert len(client.get(f"{A}/{aid}/odontograma/registros", headers=h).json) == 1
    assert client.delete(f"{A}/{aid}/odontograma/registros/{rid}", headers=h).status_code == 204
    assert client.get(f"{A}/{aid}/odontograma/registros", headers=h).json == []
