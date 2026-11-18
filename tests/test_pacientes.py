P = "/api/v1/pacientes"


def test_recepcao_lista_e_cadastra_mas_nao_le_prontuario(client, recepcao, paciente):
    _, h = recepcao
    assert client.get(P, headers=h).status_code == 200
    r = client.post(P, json={"nome_completo": "João da Silva", "cpf": "111.222.333-44"}, headers=h)
    assert r.status_code == 201
    assert client.get(f"{P}/{paciente['paciente_id']}/prontuario", headers=h).status_code == 403


def test_cadastro_cria_prontuario_e_respeita_contrato(client, aluno):
    r = client.post(P, json={"nome_completo": "Maria Oliveira", "cpf": "12345678901", "rg": "MG123456",
                             "data_nascimento": "1995-04-12", "sexo": "Feminino", "celular": "31999998888"}, headers=aluno[1])
    assert r.status_code == 201
    assert set(r.json) == {"paciente_id", "prontuario_id", "nome_completo"}
    det = client.get(f"{P}/{r.json['paciente_id']}", headers=aluno[1]).json
    assert det["prontuario_id"] == r.json["prontuario_id"] and det["data_nascimento"] == "1995-04-12"


def test_cpf_duplicado_data_futura_e_normalizacao(client, aluno, paciente):
    h = aluno[1]
    assert client.post(P, json={"nome_completo": "Outro Nome", "cpf": "123.456.789-01"}, headers=h).status_code == 409
    assert client.post(P, json={"nome_completo": "Futuro Nome", "data_nascimento": "2999-01-01"}, headers=h).status_code == 422
    assert client.post(P, json={"nome_completo": "Cpf Curto", "cpf": "123"}, headers=h).status_code == 422
    assert client.get(f"{P}?cpf=123.456.789-01", headers=h).json[0]["cpf"] == "12345678901"


def test_validacao_estrita_de_cpf_configuravel(app, client, aluno):
    app.config["CPF_STRICT_VALIDATION"] = True
    r = client.post(P, json={"nome_completo": "Cpf Errado", "cpf": "12345678901"}, headers=aluno[1])
    assert r.status_code == 422
    assert client.post(P, json={"nome_completo": "Cpf Certo", "cpf": "52998224725"}, headers=aluno[1]).status_code == 201


def test_busca_por_nome(client, aluno, paciente):
    assert len(client.get(f"{P}?busca=maria", headers=aluno[1]).json) == 1
    assert client.get(f"{P}?busca=zzz", headers=aluno[1]).json == []


def test_put_atualiza_parcialmente_e_protege_obrigatorios(client, recepcao, paciente):
    _, h = recepcao
    pid = paciente["paciente_id"]
    r = client.put(f"{P}/{pid}", json={"celular": "83999990000", "uf": "pb"}, headers=h)
    assert r.status_code == 200 and r.json["celular"] == "83999990000" and r.json["uf"] == "PB"
    assert r.json["nome_completo"] == "Maria Oliveira" and r.json["cpf"] == "12345678901"
    assert client.put(f"{P}/{pid}", json={"nome_completo": None}, headers=h).status_code == 422
    assert client.put(f"{P}/999", json={"celular": "1"}, headers=h).status_code == 404


def test_exclusao_so_admin_e_bloqueada_com_atendimentos(client, admin, aluno, paciente, especialidade_id):
    pid = paciente["paciente_id"]
    assert client.delete(f"{P}/{pid}", headers=aluno[1]).status_code == 403
    client.post("/api/v1/atendimentos", json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=aluno[1])
    assert client.delete(f"{P}/{pid}", headers=admin[1]).status_code == 409

    novo = client.post(P, json={"nome_completo": "Sem Atendimento"}, headers=admin[1]).json
    assert client.delete(f"{P}/{novo['paciente_id']}", headers=admin[1]).status_code == 204
    assert client.get(f"{P}/{novo['paciente_id']}", headers=admin[1]).status_code == 404


def test_prontuario_agregado(client, aluno, paciente):
    r = client.get(f"{P}/{paciente['paciente_id']}/prontuario", headers=aluno[1])
    assert r.status_code == 200
    assert {"id", "paciente_id", "criado_em", "paciente", "condicoes_medicas", "alergias", "medicamentos", "atendimentos"} <= set(r.json)


def test_informacoes_clinicas_crud_com_inativacao(client, aluno, professor, paciente):
    h, pid = aluno[1], paciente["paciente_id"]
    # alergias
    a = client.post(f"{P}/{pid}/alergias", json={"tipo": "ANESTESICO", "agente": "Lidocaína", "reacao": "Urticária"}, headers=h)
    assert a.status_code == 201 and a.json["ativa"] is True
    aid = a.json["id"]
    assert client.put(f"{P}/{pid}/alergias/{aid}", json={"reacao": "Edema"}, headers=h).json["reacao"] == "Edema"
    assert client.post(f"{P}/{pid}/alergias", json={"tipo": "NADA", "agente": "x"}, headers=h).status_code == 422
    assert client.post(f"{P}/{pid}/alergias", json={"tipo": "OUTRA", "agente": "Pólen"}, headers=professor[1]).status_code == 403
    assert client.delete(f"{P}/{pid}/alergias/{aid}", headers=h).status_code == 204
    assert client.get(f"{P}/{pid}/alergias", headers=h).json == []
    assert len(client.get(f"{P}/{pid}/alergias?incluir_inativos=true", headers=h).json) == 1
    # medicamentos
    m = client.post(f"{P}/{pid}/medicamentos", json={"nome": "Losartana", "dosagem": "50mg"}, headers=h)
    assert m.status_code == 201
    assert client.delete(f"{P}/{pid}/medicamentos/{m.json['id']}", headers=h).status_code == 204
    # condições médicas (catálogo + vínculo)
    cat = client.get("/api/v1/condicoes-medicas", headers=h).json
    assert cat
    c = client.post(f"{P}/{pid}/condicoes-medicas", json={"condicao_id": cat[0]["id"], "observacao": "controlada"}, headers=h)
    assert c.status_code == 201 and c.json["condicao"]["nome"] == cat[0]["nome"]
    assert client.post(f"{P}/{pid}/condicoes-medicas", json={"condicao_id": cat[0]["id"]}, headers=h).status_code == 409
    assert client.post(f"{P}/{pid}/condicoes-medicas", json={"condicao_id": 9999}, headers=h).status_code == 404
    assert client.get(f"{P}/999/alergias", headers=h).status_code == 404
    pront = client.get(f"{P}/{pid}/prontuario", headers=h).json
    assert len(pront["condicoes_medicas"]) == 1 and len(pront["alergias"]) == 1
