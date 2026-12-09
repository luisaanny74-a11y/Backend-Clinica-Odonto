"""Quem aprovou ou pediu correção: nome visível, retorno do professor só para o dono da ficha."""
import pytest

from app.models.enums import PerfilUsuario

A = "/api/v1/atendimentos"
F = "/api/v1/fichas"
CORRECAO = {"decisao": "CORRECAO_SOLICITADA", "observacao": "Rever a HDA"}
APROVADA = {"decisao": "APROVADA"}


@pytest.fixture()
def colega(api):
    return api.as_(PerfilUsuario.ALUNO)[1]


@pytest.fixture()
def outro_professor(api):
    return api.as_(PerfilUsuario.PROFESSOR)[1]


@pytest.fixture()
def cena(client, aluno, paciente, especialidade_id):
    h = aluno[1]
    corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}

    class Cena:
        aid = client.post(A, json=corpo, headers=h).json["id"]
        fid = client.post(f"{A}/{aid}/fichas/semiologia", headers=h).json["id"]

        def enviar(self):
            assert client.patch(f"{F}/{self.fid}/submeter", headers=h).status_code == 200

        def decidir(self, corpo, professor):
            assert client.post(f"{F}/{self.fid}/aprovacoes", json=corpo, headers=professor).status_code == 200

        def linha(self, headers):
            url = f"/api/v1/pacientes/{paciente['paciente_id']}/prontuario"
            return client.get(url, headers=headers).json["atendimentos"][0]

        def em_todo_lugar(self, dono, professor):
            """A decisão em cada resposta que traz a ficha ou o atendimento."""
            fichas = client.get(F, headers=professor).json
            return [
                client.get(f"{F}/{self.fid}", headers=dono).json["ultima_decisao"],
                client.get(f"{A}/{self.aid}", headers=dono).json["ultima_decisao"],
                client.get(f"{A}/meus", headers=dono).json[0]["ultima_decisao"],
                self.linha(dono)["ultima_decisao"],
                *[f["ultima_decisao"] for f in fichas],
                *[a["ultima_decisao"] for a in client.get(A, headers=professor).json],
            ]

    return Cena()


def test_decisao_acompanha_o_status_da_ficha(client, cena, aluno, professor, outro_professor):
    ha, hp = aluno[1], professor[1]
    assert set(map(str, cena.em_todo_lugar(ha, hp))) == {"None"}

    cena.enviar()
    assert set(map(str, cena.em_todo_lugar(ha, hp))) == {"None"}

    cena.decidir(CORRECAO, hp)
    correcoes = cena.em_todo_lugar(ha, hp)
    assert len(correcoes) == 6
    assert all(item == correcoes[0] for item in correcoes)
    assert correcoes[0]["decisao"] == "CORRECAO_SOLICITADA"

    # reenviada: aguarda uma nova decisão
    cena.enviar()
    assert set(map(str, cena.em_todo_lugar(ha, hp))) == {"None"}

    cena.decidir(APROVADA, outro_professor)
    aprovadas = cena.em_todo_lugar(ha, hp)
    assert all(item == aprovadas[0] for item in aprovadas)
    assert aprovadas[0]["decisao"] == "APROVADA"
    assert aprovadas[0]["professor_nome"] != correcoes[0]["professor_nome"]

    # as duas decisões continuam registradas, cada uma com o seu professor
    nomes = [d["professor_nome"] for d in client.get(f"{F}/{cena.fid}/aprovacoes", headers=ha).json]
    assert nomes == [correcoes[0]["professor_nome"], aprovadas[0]["professor_nome"]]


def test_so_o_nome_do_professor_e_enviado(cena, aluno, professor):
    cena.enviar()
    cena.decidir(APROVADA, professor[1])
    decisao = cena.linha(aluno[1])["ultima_decisao"]
    assert set(decisao) == {"professor_nome", "decisao", "observacao", "criado_em"}


def test_colega_nao_recebe_o_retorno_da_correcao(client, cena, paciente, aluno, professor, admin, colega):
    cena.enviar()
    cena.decidir(CORRECAO, professor[1])
    for h in (aluno[1], professor[1], admin[1]):
        linha = cena.linha(h)
        assert linha["observacao_correcao"] == "Rever a HDA"
        assert linha["ultima_decisao"]["professor_nome"]
    # o colega não vê atendimentos que ainda não foram aprovados
    url = f"/api/v1/pacientes/{paciente['paciente_id']}/prontuario"
    assert client.get(url, headers=colega).json["atendimentos"] == []


def test_colega_le_a_ficha_aprovada_mas_nao_o_historico(client, cena, aluno, professor, admin, colega):
    cena.enviar()
    cena.decidir(APROVADA, professor[1])
    ficha = client.get(f"{F}/{cena.fid}", headers=colega)
    assert ficha.status_code == 200
    assert ficha.json["ultima_decisao"] == cena.linha(colega)["ultima_decisao"]
    assert ficha.json["ultima_decisao"]["professor_nome"].startswith("Professor")
    for caminho in ("aprovacoes", "historico"):
        url = f"{F}/{cena.fid}/{caminho}"
        assert client.get(url, headers=colega).status_code == 403
        for h in (aluno[1], professor[1], admin[1]):
            assert client.get(url, headers=h).status_code == 200


def test_recepcao_nao_recebe_nada(client, cena, professor, paciente, recepcao):
    cena.enviar()
    cena.decidir(APROVADA, professor[1])
    for url in (
        F, f"{F}/{cena.fid}", f"{F}/{cena.fid}/aprovacoes", f"{F}/{cena.fid}/historico",
        A, f"{A}/{cena.aid}", f"/api/v1/pacientes/{paciente['paciente_id']}/prontuario",
    ):
        assert client.get(url, headers=recepcao[1]).status_code == 403
