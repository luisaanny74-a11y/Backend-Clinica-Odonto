"""Rascunho é só do aluno: o professor recebe apenas o que já foi enviado."""
import pytest

from app.models import PerfilUsuario

A = "/api/v1/atendimentos"
F = "/api/v1/fichas"


@pytest.fixture()
def outro_aluno(api):
    return api.as_(PerfilUsuario.ALUNO)


@pytest.fixture()
def cena(client, aluno, paciente, especialidade_id):
    """Cria atendimentos com sinais vitais e uma marcação no odontograma."""
    h = aluno[1]
    condicao = client.get("/api/v1/condicoes-odontologicas", headers=h).json[0]["id"]

    class Cena:
        prontuario = paciente["prontuario_id"]
        paciente_id = paciente["paciente_id"]

        @staticmethod
        def atendimento():
            corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}
            aid = client.post(A, json=corpo, headers=h).json["id"]
            assert client.post(f"{A}/{aid}/sinais-vitais", json={"pulso": 70}, headers=h).status_code == 201
            marca = {"numero_dente": 11, "face": "MESIAL", "condicao_id": condicao}
            assert client.post(f"{A}/{aid}/odontograma/registros", json=marca, headers=h).status_code == 201
            return aid

        @staticmethod
        def ficha(aid, *passos, professor=None):
            fid = client.post(f"{A}/{aid}/fichas/semiologia", headers=h).json["id"]
            for passo in passos:
                if passo == "enviar":
                    assert client.patch(f"{F}/{fid}/submeter", headers=h).status_code == 200
                else:
                    corpo = {"decisao": passo, "observacao": "Rever"}
                    assert client.post(f"{F}/{fid}/aprovacoes", json=corpo, headers=professor).status_code == 200
            return fid

    return Cena


def _ve(client, cena, h, aid):
    """Em quais pontos este usuário recebe o atendimento."""
    odontograma = client.get(f"/api/v1/prontuarios/{cena.prontuario}/odontograma", headers=h).json["registros"]
    prontuario = client.get(f"/api/v1/pacientes/{cena.paciente_id}/prontuario", headers=h).json["atendimentos"]
    sinais = client.get(f"{A}/{aid}/sinais-vitais", headers=h)
    um = client.get(f"{A}/{aid}/sinais-vitais/{sinais.json[0]['id'] if sinais.status_code == 200 else 1}", headers=h)
    return {
        "odontograma": aid in [r["atendimento_id"] for r in odontograma],
        "prontuario": aid in [a["id"] for a in prontuario],
        "atendimento": client.get(f"{A}/{aid}", headers=h).status_code == 200,
        "sinais": sinais.status_code == 200,
        "sinal": um.status_code == 200,
        "registros": client.get(f"{A}/{aid}/odontograma/registros", headers=h).status_code == 200,
    }


@pytest.mark.parametrize(
    "passos, professor_ve",
    [
        (None, False),  # sem ficha
        ((), False),  # rascunho
        (("enviar",), True),
        (("enviar", "CORRECAO_SOLICITADA"), True),
        (("enviar", "APROVADA"), True),
    ],
)
def test_professor_so_recebe_o_que_foi_enviado(client, cena, aluno, professor, admin, passos, professor_ve):
    hp = professor[1]
    aid = cena.atendimento()
    if passos is not None:
        cena.ficha(aid, *passos, professor=hp)

    assert set(_ve(client, cena, hp, aid).values()) == {professor_ve}
    assert (aid in [a["id"] for a in client.get(A, headers=hp).json]) is professor_ve
    # aluno e coordenação não mudam
    for h in (aluno[1], admin[1]):
        assert set(_ve(client, cena, h, aid).values()) == {True}
    assert aid in [a["id"] for a in client.get(A, headers=admin[1]).json]


def test_ficha_em_rascunho_nao_existe_para_o_professor(client, cena, aluno, professor, admin):
    hp = professor[1]
    fid = cena.ficha(cena.atendimento())
    for caminho in ("", "/aprovacoes", "/historico"):
        assert client.get(f"{F}/{fid}{caminho}", headers=hp).status_code == 404
        for h in (aluno[1], admin[1]):
            assert client.get(f"{F}/{fid}{caminho}", headers=h).status_code == 200
    assert client.get(F, headers=hp).json == []
    assert client.get(f"{F}?status=RASCUNHO", headers=hp).json == []
    assert client.get(f"{A}?status=RASCUNHO", headers=hp).json == []


def test_rascunho_novo_nao_esconde_a_ficha_aprovada(client, cena, aluno, professor):
    hp = professor[1]
    aid = cena.atendimento()
    aprovada = cena.ficha(aid, "enviar", "APROVADA", professor=hp)
    rascunho = cena.ficha(aid)

    prontuario = client.get(f"/api/v1/pacientes/{cena.paciente_id}/prontuario", headers=hp).json
    lista = client.get(A, headers=hp).json
    for item in (client.get(f"{A}/{aid}", headers=hp).json, lista[0], prontuario["atendimentos"][0]):
        assert (item["ficha_id"], item["status"]) == (aprovada, "APROVADA")
    assert client.get(f"{A}?status=RASCUNHO", headers=hp).json == []
    assert client.get(f"{A}/{aid}", headers=aluno[1]).json["ficha_id"] == rascunho


@pytest.mark.parametrize(
    "passos, situacao",
    [
        (None, "RASCUNHO"),
        ((), "RASCUNHO"),
        (("enviar",), "EM_REVISAO"),
        (("enviar", "CORRECAO_SOLICITADA"), "EM_REVISAO"),
        (("enviar", "CORRECAO_SOLICITADA", "enviar"), "EM_REVISAO"),
        (("enviar", "APROVADA"), "APROVADA"),
    ],
)
def test_situacao_de_cada_marca(client, cena, aluno, outro_aluno, professor, admin, passos, situacao):
    hp = professor[1]
    aid, outro = cena.atendimento(), cena.atendimento()
    cena.ficha(outro, "enviar", "APROVADA", professor=hp)  # antes: só pode haver um rascunho por paciente
    if passos is not None:
        cena.ficha(aid, *passos, professor=hp)

    def situacoes(h):
        r = client.get(f"/api/v1/prontuarios/{cena.prontuario}/odontograma", headers=h).json["registros"]
        return {x["atendimento_id"]: x["situacao"] for x in r}

    # o dono do atendimento e o admin veem tudo; o colega, só o aprovado
    for h in (aluno[1], admin[1]):
        assert situacoes(h) == {aid: situacao, outro: "APROVADA"}
    so_aprovado = {outro: "APROVADA"} if situacao != "APROVADA" else {aid: situacao, outro: "APROVADA"}
    assert situacoes(outro_aluno[1]) == so_aprovado
    esperado = {outro: "APROVADA"} if situacao == "RASCUNHO" else {aid: situacao, outro: "APROVADA"}
    assert situacoes(hp) == esperado


def test_situacao_acompanha_cancelar_e_reabrir(client, cena, aluno, professor):
    h, hp = aluno[1], professor[1]
    fid = cena.ficha(cena.atendimento(), "enviar")

    def situacao():
        url = f"/api/v1/prontuarios/{cena.prontuario}/odontograma"
        return client.get(url, headers=h).json["registros"][0]["situacao"]

    assert client.patch(f"{F}/{fid}/cancelar-envio", headers=h).status_code == 200
    assert situacao() == "RASCUNHO"
    assert client.patch(f"{F}/{fid}/submeter", headers=h).status_code == 200
    assert client.post(f"{F}/{fid}/aprovacoes", json={"decisao": "APROVADA"}, headers=hp).status_code == 200
    assert situacao() == "APROVADA"
    assert client.patch(f"{F}/{fid}/reabrir", json={"motivo": "Dente trocado"}, headers=hp).status_code == 200
    assert situacao() == "EM_REVISAO"


def test_correcao_zera_vitais_e_encaminhamento_so_do_dono(client, cena, aluno, outro_aluno, professor, admin,
                                                          especialidade_id):
    h, hp = aluno[1], professor[1]
    aid = cena.atendimento()
    fid = cena.ficha(aid)
    corpo = {"necessita_encaminhamento": True, "especialidade_encaminhamento_id": especialidade_id}
    assert client.patch(f"{F}/{fid}", json=corpo, headers=h).status_code == 200
    assert client.patch(f"{F}/{fid}/submeter", headers=h).status_code == 200
    url = f"{A}/{aid}/sinais-vitais"
    sid = client.get(url, headers=h).json[0]["id"]
    limpar = {"especialidade_encaminhamento_id": None}

    # aguardando aprovação: nem o dono
    assert client.delete(f"{url}/{sid}", headers=h).status_code >= 400
    corpo = {"decisao": "CORRECAO_SOLICITADA", "observacao": "Rever"}
    assert client.post(f"{F}/{fid}/aprovacoes", json=corpo, headers=hp).status_code == 200
    for outro in (outro_aluno[1], hp, admin[1]):
        assert client.delete(f"{url}/{sid}", headers=outro).status_code == 403
        assert client.patch(f"{F}/{fid}", json=limpar, headers=outro).status_code == 403
    assert client.delete(f"{url}/{sid}", headers=h).status_code == 204
    assert client.patch(f"{F}/{fid}", json=limpar, headers=h).status_code == 200
    ficha = client.get(f"{F}/{fid}", headers=h).json["semiologia"]
    assert ficha["especialidade_encaminhamento_id"] is None
    assert client.get(url, headers=h).json == []


@pytest.mark.parametrize(
    "passos, colega_ve, professor_ve",
    [
        ((), False, False),
        (("enviar",), False, True),
        (("enviar", "CORRECAO_SOLICITADA"), False, True),
        (("enviar", "APROVADA"), True, True),
    ],
)
def test_relatos_no_prontuario(client, cena, aluno, outro_aluno, professor, admin, passos, colega_ve, professor_ve):
    hp = professor[1]
    vazia = cena.ficha(cena.atendimento(), "enviar")  # antes: só pode haver um rascunho por paciente
    fid = cena.ficha(cena.atendimento())
    texto = {"medicamentos_alergias": " Alergia a dipirona "}
    assert client.patch(f"{F}/{fid}", json=texto, headers=aluno[1]).status_code == 200
    for passo in passos:
        if passo == "enviar":
            assert client.patch(f"{F}/{fid}/submeter", headers=aluno[1]).status_code == 200
        else:
            corpo = {"decisao": passo, "observacao": "Rever"}
            assert client.post(f"{F}/{fid}/aprovacoes", json=corpo, headers=hp).status_code == 200

    def relatos(h):
        return client.get(f"/api/v1/pacientes/{cena.paciente_id}/prontuario", headers=h).json["relatos"]

    esperado = relatos(aluno[1])
    assert [(r["ficha_id"], r["texto"]) for r in esperado] == [(fid, "Alergia a dipirona")]
    assert vazia not in [r["ficha_id"] for r in esperado]
    assert relatos(admin[1]) == esperado
    assert relatos(outro_aluno[1]) == (esperado if colega_ve else [])
    assert relatos(hp) == (esperado if professor_ve else [])


def test_relatos_do_mais_novo_para_o_mais_antigo(client, cena, aluno, professor):
    fichas = []
    for texto in ("Antiga", "Nova"):
        fid = cena.ficha(cena.atendimento())
        corpo = {"medicamentos_alergias": texto}
        assert client.patch(f"{F}/{fid}", json=corpo, headers=aluno[1]).status_code == 200
        assert client.patch(f"{F}/{fid}/submeter", headers=aluno[1]).status_code == 200
        fichas.append(fid)
    url = f"/api/v1/pacientes/{cena.paciente_id}/prontuario"
    assert [r["texto"] for r in client.get(url, headers=aluno[1]).json["relatos"]] == ["Nova", "Antiga"]


def test_formato_das_respostas_e_o_mesmo(client, cena, aluno, professor):
    aid = cena.atendimento()
    cena.ficha(aid, "enviar")
    for url in (
        f"{A}/{aid}",
        f"/api/v1/prontuarios/{cena.prontuario}/odontograma",
        f"/api/v1/pacientes/{cena.paciente_id}/prontuario",
    ):
        assert client.get(url, headers=professor[1]).json == client.get(url, headers=aluno[1]).json
