"""Odontograma: histórico de eventos e mudança de condições já aprovadas."""
import pytest

from app.models import PerfilUsuario

A, F, O, P = "/api/v1/atendimentos", "/api/v1/fichas", "/api/v1/odontograma", "/api/v1/prontuarios"
MOTIVO = "Restaurada na clínica em novembro."


@pytest.fixture()
def condicoes(client, aluno):
    return [c["id"] for c in client.get("/api/v1/condicoes-odontologicas", headers=aluno[1]).json]


@pytest.fixture()
def pront(paciente):
    return paciente["prontuario_id"]


def novo_atendimento(client, headers, pront, especialidade_id):
    return client.post(A, json={"prontuario_id": pront, "especialidade_id": especialidade_id}, headers=headers).json["id"]


def marca(client, headers, atendimento, condicao, dente=16, face="OCLUSAL"):
    r = client.post(f"{A}/{atendimento}/odontograma/registros", headers=headers,
                    json={"numero_dente": dente, "face": face, "condicao_id": condicao})
    assert r.status_code == 201, r.json
    return r.json["id"]


def aprova(client, aluno, professor, atendimento):
    ficha = client.post(f"{A}/{atendimento}/fichas/semiologia", headers=aluno[1]).json["id"]
    assert client.patch(f"{F}/{ficha}/submeter", headers=aluno[1]).status_code == 200
    r = client.post(f"{F}/{ficha}/aprovacoes", json={"decisao": "APROVADA", "observacao": "Ok"}, headers=professor[1])
    assert r.status_code == 200, r.json
    return ficha


@pytest.fixture()
def cenario(client, aluno, professor, pront, especialidade_id, condicoes):
    """Atendimento 1 aprovado com uma marca; atendimento 2 aberto."""
    a1 = novo_atendimento(client, aluno[1], pront, especialidade_id)
    reg = marca(client, aluno[1], a1, condicoes[0])
    aprova(client, aluno, professor, a1)
    a2 = novo_atendimento(client, aluno[1], pront, especialidade_id)
    return {"a1": a1, "a2": a2, "reg": reg, "c": condicoes}


def url(a, reg, acao):
    return f"{A}/{a}/odontograma/registros/{reg}/{acao}"


# --- histórico de eventos -------------------------------------------------------------
def test_historico_registra_criacao_edicao_e_exclusao(client, aluno, pront, especialidade_id, condicoes):
    a = novo_atendimento(client, aluno[1], pront, especialidade_id)
    reg = marca(client, aluno[1], a, condicoes[0])
    assert client.put(f"{A}/{a}/odontograma/registros/{reg}", json={"face": "MESIAL"}, headers=aluno[1]).status_code == 200
    assert client.put(f"{A}/{a}/odontograma/registros/{reg}", json={"face": "MESIAL"}, headers=aluno[1]).status_code == 200  # sem mudança
    assert client.delete(f"{A}/{a}/odontograma/registros/{reg}", headers=aluno[1]).status_code == 204
    r = client.get(f"{P}/{pront}/odontograma/historico", headers=aluno[1])
    assert r.status_code == 200
    eventos = r.json["eventos"]
    assert [e["acao"] for e in eventos] == ["CRIADA", "EDITADA", "EXCLUIDA"]
    assert eventos[0]["antes"] is None and eventos[0]["depois"]["face"] == "OCLUSAL"
    assert eventos[1]["antes"]["face"] == "OCLUSAL" and eventos[1]["depois"]["face"] == "MESIAL"
    assert eventos[2]["depois"] is None and eventos[2]["antes"]["numero_dente"] == 16
    assert eventos[0]["registro_id"] == reg and eventos[0]["usuario_nome"]


def test_historico_vazio_e_prontuario_inexistente(client, aluno, pront):
    assert client.get(f"{P}/{pront}/odontograma/historico", headers=aluno[1]).json == {"eventos": []}
    assert client.get(f"{P}/9999/odontograma/historico", headers=aluno[1]).status_code == 404


def test_historico_nao_mostra_rascunhos_ao_professor_nem_a_recepcao(client, aluno, professor, recepcao, pront,
                                                                      especialidade_id, condicoes):
    a = novo_atendimento(client, aluno[1], pront, especialidade_id)
    marca(client, aluno[1], a, condicoes[0])
    assert client.get(f"{P}/{pront}/odontograma/historico", headers=professor[1]).json == {"eventos": []}
    assert len(client.get(f"{P}/{pront}/odontograma/historico", headers=aluno[1]).json["eventos"]) == 1
    assert client.get(f"{P}/{pront}/odontograma/historico", headers=recepcao[1]).status_code == 403
    assert client.get(f"{P}/{pront}/odontograma/historico").status_code == 401


# --- substituir -----------------------------------------------------------------------
def test_substituir_cria_registro_novo_e_preserva_o_aprovado(client, aluno, cenario, pront):
    c = cenario
    r = client.post(url(c["a2"], c["reg"], "substituir"), headers=aluno[1],
                    json={"numero_dente": 99, "face": "OCLUSAL", "condicao_id": c["c"][1], "motivo": MOTIVO})
    assert r.status_code == 201, r.json
    assert r.json["substitui_id"] == c["reg"] and r.json["tipo"] == "MARCA" and r.json["motivo"] == MOTIVO
    assert r.json["numero_dente"] == 16 and r.json["atendimento_id"] == c["a2"]  # dente é o da marca aprovada
    registros = client.get(f"{P}/{pront}/odontograma", headers=aluno[1]).json["registros"]
    original = next(x for x in registros if x["id"] == c["reg"])
    assert original["condicao_id"] == c["c"][0] and original["situacao"] == "APROVADA"
    assert original["tipo"] == "MARCA" and original["substitui_id"] is None
    nova = next(x for x in registros if x["id"] == r.json["id"])
    assert nova["situacao"] == "RASCUNHO"
    acoes = [e["acao"] for e in client.get(f"{P}/{pront}/odontograma/historico", headers=aluno[1]).json["eventos"]]
    assert acoes == ["CRIADA", "CRIADA"]


def test_substituir_exige_motivo_e_mudanca(client, aluno, cenario):
    c = cenario
    base = {"face": "OCLUSAL", "condicao_id": c["c"][1]}
    assert client.post(url(c["a2"], c["reg"], "substituir"), json={**base, "motivo": "curto"}, headers=aluno[1]).status_code == 422
    assert client.post(url(c["a2"], c["reg"], "substituir"), json={**base}, headers=aluno[1]).status_code == 422
    igual = client.post(url(c["a2"], c["reg"], "substituir"), headers=aluno[1],
                        json={"face": "OCLUSAL", "condicao_id": c["c"][0], "observacao": "", "motivo": MOTIVO})
    assert igual.status_code == 422 and "Nada mudou" in str(igual.json)


def test_so_uma_mudanca_pendente_e_desfazer(client, aluno, cenario):
    c = cenario
    corpo = {"condicao_id": c["c"][1], "motivo": MOTIVO}
    nova = client.post(url(c["a2"], c["reg"], "substituir"), json=corpo, headers=aluno[1]).json["id"]
    dup = client.post(url(c["a2"], c["reg"], "remover"), json={"motivo": MOTIVO}, headers=aluno[1])
    assert dup.status_code == 409 and "pendente" in dup.json["detail"]
    assert client.delete(f"{A}/{c['a2']}/odontograma/registros/{nova}", headers=aluno[1]).status_code == 204
    assert client.post(url(c["a2"], c["reg"], "remover"), json={"motivo": MOTIVO}, headers=aluno[1]).status_code == 201


def test_pedir_remocao_copia_a_marca(client, aluno, cenario):
    c = cenario
    r = client.post(url(c["a2"], c["reg"], "remover"), json={"motivo": "Diagnóstico revisto: era mancha."}, headers=aluno[1])
    assert r.status_code == 201
    assert r.json["tipo"] == "REMOCAO" and r.json["substitui_id"] == c["reg"]
    assert (r.json["numero_dente"], r.json["face"], r.json["condicao_id"]) == (16, "OCLUSAL", c["c"][0])
    assert client.put(f"{A}/{c['a2']}/odontograma/registros/{r.json['id']}", json={"face": "MESIAL"},
                      headers=aluno[1]).status_code == 409
    assert client.post(url(c["a2"], c["reg"], "remover"), json={"motivo": "curto"}, headers=aluno[1]).status_code == 422


def test_origem_precisa_ser_aprovada_de_outro_atendimento_e_do_mesmo_prontuario(
        client, aluno, professor, cenario, pront, especialidade_id):
    c = cenario
    # marca do próprio atendimento aberto
    propria = marca(client, aluno[1], c["a2"], c["c"][0], dente=21)
    assert client.post(url(c["a2"], propria, "remover"), json={"motivo": MOTIVO}, headers=aluno[1]).status_code == 409
    # marca de atendimento ainda não aprovado (outro atendimento aberto do aluno)
    a3 = novo_atendimento(client, aluno[1], pront, especialidade_id)
    nao_aprovada = marca(client, aluno[1], a3, c["c"][0], dente=22)
    assert client.post(url(c["a2"], nao_aprovada, "remover"), json={"motivo": MOTIVO}, headers=aluno[1]).status_code == 409
    # inexistente e de outro prontuário
    assert client.post(url(c["a2"], 99999, "remover"), json={"motivo": MOTIVO}, headers=aluno[1]).status_code == 404
    outro = client.post("/api/v1/pacientes", json={"nome_completo": "Outro Paciente"}, headers=aluno[1]).json
    ao = novo_atendimento(client, aluno[1], outro["prontuario_id"], especialidade_id)
    reg_o = marca(client, aluno[1], ao, c["c"][0])
    aprova(client, aluno, professor, ao)
    assert client.post(url(c["a2"], reg_o, "remover"), json={"motivo": MOTIVO}, headers=aluno[1]).status_code == 404


def test_so_o_aluno_dono_do_atendimento_aberto(client, api, aluno, professor, cenario):
    c = cenario
    outro = api.as_(PerfilUsuario.ALUNO)
    assert client.post(url(c["a2"], c["reg"], "remover"), json={"motivo": MOTIVO}, headers=outro[1]).status_code == 403
    assert client.post(url(c["a2"], c["reg"], "remover"), json={"motivo": MOTIVO}, headers=professor[1]).status_code == 403


def test_atendimento_com_ficha_enviada_nao_aceita_mudanca(client, aluno, cenario):
    c = cenario
    ficha = client.post(f"{A}/{c['a2']}/fichas/semiologia", headers=aluno[1]).json["id"]
    client.patch(f"{F}/{ficha}/submeter", headers=aluno[1])
    assert client.post(url(c["a2"], c["reg"], "remover"), json={"motivo": MOTIVO}, headers=aluno[1]).status_code == 400


def test_aprovada_a_mudanca_a_condicao_nao_pode_ser_alterada_de_novo(client, aluno, professor, cenario, pront,
                                                                      especialidade_id):
    c = cenario
    client.post(url(c["a2"], c["reg"], "substituir"), json={"condicao_id": c["c"][1], "motivo": MOTIVO}, headers=aluno[1])
    aprova(client, aluno, professor, c["a2"])
    a3 = novo_atendimento(client, aluno[1], pront, especialidade_id)
    r = client.post(url(a3, c["reg"], "remover"), json={"motivo": MOTIVO}, headers=aluno[1])
    assert r.status_code == 409 and "já foi" in r.json["detail"]
