"""Campos que as telas precisam para mostrar dados reais (nomes, histórico, busca)."""
from datetime import datetime

import pytest

from app.extensions import db
from app.models import Ficha

A = "/api/v1/atendimentos"
F = "/api/v1/fichas"


@pytest.fixture()
def ficha_aprovada(client, aluno, professor, paciente, especialidade_id):
    ha, hp = aluno[1], professor[1]
    atendimento = client.post(
        A, json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=ha
    ).json
    ficha = client.post(f"{A}/{atendimento['id']}/fichas/semiologia", headers=ha).json
    client.patch(f"{F}/{ficha['id']}", headers=ha, json={
        "necessita_encaminhamento": True, "especialidade_encaminhamento_id": especialidade_id,
    })
    client.patch(f"{F}/{ficha['id']}/submeter", headers=ha)
    client.post(f"{F}/{ficha['id']}/aprovacoes", json={"decisao": "APROVADA"}, headers=hp)
    return ficha


def test_fichas_trazem_paciente_aluno_e_nome_da_especialidade(client, professor, paciente, ficha_aprovada):
    hp = professor[1]
    item = client.get(f"{F}?status=APROVADA", headers=hp).json[0]
    assert item["paciente"]["id"] == paciente["paciente_id"]
    assert item["paciente"]["nome_completo"] == paciente["nome_completo"]
    assert item["aluno"]["nome"].startswith("Aluno")
    detalhe = client.get(f"{F}/{item['id']}", headers=hp).json
    assert detalhe["semiologia"]["especialidade_encaminhamento_nome"] == "Semiologia"


def test_aprovacoes_e_historico_trazem_o_nome_de_quem_agiu(client, professor, ficha_aprovada):
    hp = professor[1]
    aprovacao = client.get(f"{F}/{ficha_aprovada['id']}/aprovacoes", headers=hp).json[0]
    assert aprovacao["professor_nome"].startswith("Professor")
    historico = client.get(f"{F}/{ficha_aprovada['id']}/historico", headers=hp).json
    assert [h["status_novo"] for h in historico] == ["RASCUNHO", "AGUARDANDO_APROVACAO", "APROVADA"]
    assert all(h["usuario_nome"] for h in historico)


def test_historico_e_decisoes_seguem_a_data_e_desempatam_pelo_id(
    app, client, aluno, professor, paciente, especialidade_id
):
    ha, hp = aluno[1], professor[1]
    atendimento = client.post(
        A, json={"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}, headers=ha
    ).json
    fid = client.post(f"{A}/{atendimento['id']}/fichas/semiologia", headers=ha).json["id"]
    for obs in ("primeira", "segunda"):
        client.patch(f"{F}/{fid}/submeter", headers=ha)
        client.post(
            f"{F}/{fid}/aprovacoes", json={"decisao": "CORRECAO_SOLICITADA", "observacao": obs}, headers=hp
        )

    def datar(datas_historico, datas_decisoes):
        with app.app_context():
            ficha = db.session.get(Ficha, fid)
            for lista, datas in ((ficha.historico_status, datas_historico), (ficha.aprovacoes, datas_decisoes)):
                for item, data in zip(sorted(lista, key=lambda x: x.id), datas, strict=True):
                    item.criado_em = data
            db.session.commit()

    def ids(caminho):
        return [x["id"] for x in client.get(f"{F}/{fid}/{caminho}", headers=hp).json]

    # datas ao contrário do cadastro: vale a data
    datar([datetime(2026, 1, 9 - i) for i in range(5)], [datetime(2026, 1, 9), datetime(2026, 1, 8)])
    for caminho in ("historico", "aprovacoes"):
        assert ids(caminho) == sorted(ids(caminho), reverse=True)
    with app.app_context():
        assert db.session.get(Ficha, fid).ultima_decisao.observacao == "primeira"

    # datas iguais: vale a ordem de cadastro
    igual = datetime(2026, 1, 1)
    datar([igual] * 5, [igual] * 2)
    for caminho in ("historico", "aprovacoes"):
        assert ids(caminho) == sorted(ids(caminho))
    with app.app_context():
        assert db.session.get(Ficha, fid).ultima_decisao.observacao == "segunda"


def test_atendimentos_e_prontuario_trazem_nomes(client, professor, paciente, ficha_aprovada):
    hp = professor[1]
    atendimento = client.get(A, headers=hp).json[0]
    assert atendimento["paciente_nome"] == paciente["nome_completo"]
    assert atendimento["paciente_id"] == paciente["paciente_id"]
    assert atendimento["aluno_nome"].startswith("Aluno")
    prontuario = client.get(f"/api/v1/pacientes/{paciente['paciente_id']}/prontuario", headers=hp).json
    assert prontuario["atendimentos"][0]["aluno_nome"].startswith("Aluno")


def test_busca_de_paciente_por_codigo_do_prontuario(client, aluno, paciente):
    h = aluno[1]
    codigo = f"{paciente['prontuario_id']:06d}"
    r = client.get(f"/api/v1/pacientes?busca={codigo}", headers=h)
    assert [p["id"] for p in r.json] == [paciente["paciente_id"]]
    assert client.get("/api/v1/pacientes?busca=999999", headers=h).json == []
