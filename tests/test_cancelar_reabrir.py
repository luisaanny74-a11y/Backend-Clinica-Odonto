"""Cancelar envio, reabrir ficha aprovada e travas de edição/exclusão."""
from datetime import datetime

import pytest
from sqlalchemy import event

from app.extensions import db
from app.models import Aprovacao, Ficha, HistoricoStatusFicha
from app.models.enums import DecisaoAprovacao, PerfilUsuario

A = "/api/v1/atendimentos"
F = "/api/v1/fichas"
CORRECAO = {"decisao": "CORRECAO_SOLICITADA", "observacao": "Rever a HDA"}
APROVADA = {"decisao": "APROVADA"}
MOTIVO = {"motivo": "Aprovada por engano"}


@pytest.fixture()
def cena(client, aluno, professor, paciente, especialidade_id):
    h = aluno[1]
    corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}

    class Cena:
        aid = client.post(A, json=corpo, headers=h).json["id"]
        fid = client.post(f"{A}/{aid}/fichas/semiologia", headers=h).json["id"]
        url = f"{F}/{fid}"

        def enviar(self):
            assert client.patch(f"{self.url}/submeter", headers=h).status_code == 200

        def decidir(self, corpo, headers=professor[1]):
            assert client.post(f"{self.url}/aprovacoes", json=corpo, headers=headers).status_code == 200

        def aprovar(self):
            self.enviar()
            self.decidir(APROVADA)

        def cancelar(self, headers=h):
            return client.patch(f"{self.url}/cancelar-envio", headers=headers)

        def reabrir(self, headers=professor[1], corpo=MOTIVO):
            return client.patch(f"{self.url}/reabrir", json=corpo, headers=headers)

        def ver(self, headers=h):
            return client.get(self.url, headers=headers).json

        def eventos(self):
            return [x["evento"] for x in client.get(f"{self.url}/historico", headers=h).json]

    return Cena()


# --- cancelar envio ---------------------------------------------------------------
def test_cancelar_primeiro_envio_volta_a_rascunho_e_permite_excluir(client, cena, aluno, professor):
    cena.enviar()
    r = cena.cancelar()
    assert r.status_code == 200 and r.json["status"] == "RASCUNHO"
    ficha = cena.ver()
    assert ficha["enviada_em"] is None and ficha["versao"] == 1
    assert cena.eventos() == ["CRIADA", "ENVIADA", "ENVIO_CANCELADO"]
    # voltou a ser só do aluno
    assert client.get(cena.url, headers=professor[1]).status_code == 404
    assert client.post(f"{cena.url}/aprovacoes", json=APROVADA, headers=professor[1]).status_code == 404
    cena.enviar()
    assert cena.eventos()[-1] == "ENVIADA"
    cena.cancelar()
    assert client.delete(cena.url, headers=aluno[1]).status_code == 204
    assert client.get(f"{A}/{cena.aid}", headers=aluno[1]).status_code == 404


def test_cancelar_reenvio_volta_para_correcao_e_nunca_pode_ser_excluida(client, cena, aluno):
    cena.enviar()
    primeira = cena.ver()["enviada_em"]
    cena.decidir(CORRECAO)
    for _ in range(2):  # cancelar duas vezes não confunde a data do envio avaliado
        cena.enviar()
        assert cena.ver()["versao"] == 2
        r = cena.cancelar()
        assert r.status_code == 200 and r.json["status"] == "CORRECAO_SOLICITADA"
        ficha = cena.ver()
        assert ficha["versao"] == 1 and ficha["enviada_em"][:16] == primeira[:16]
        assert ficha["ultima_decisao"]["decisao"] == "CORRECAO_SOLICITADA" and ficha["reabertura"] is None
    assert cena.eventos()[:5] == ["CRIADA", "ENVIADA", "CORRECAO_SOLICITADA", "REENVIADA", "ENVIO_CANCELADO"]
    assert client.delete(cena.url, headers=aluno[1]).status_code == 400


def test_cancelar_so_o_dono_e_so_enquanto_aguarda(api, cena, professor, admin, recepcao):
    assert cena.cancelar().status_code == 409  # rascunho
    cena.enviar()
    for h in (professor[1], admin[1], recepcao[1], api.as_(PerfilUsuario.ALUNO)[1]):
        assert cena.cancelar(h).status_code == 403
    cena.decidir(APROVADA)
    r = cena.cancelar()
    assert r.status_code == 409 and "já decidiu" in r.json["detail"]


# --- reabrir ------------------------------------------------------------------------
@pytest.mark.parametrize("perfil", [PerfilUsuario.PROFESSOR, PerfilUsuario.ADMIN])
def test_reabrir_guarda_quem_aprovou_e_quem_reabriu(client, api, cena, aluno, perfil):
    _, h = api.as_(perfil)
    nome = client.get("/api/v1/usuarios/me", headers=h).json["nome"]
    cena.aprovar()
    autor = cena.ver()["ultima_decisao"]["professor_nome"]
    r = cena.reabrir(h)
    assert r.status_code == 200 and r.json["status"] == "CORRECAO_SOLICITADA"

    ficha = cena.ver()
    assert ficha["aprovada_em"] is None
    re = ficha["reabertura"]
    assert (re["aprovada_por"], re["reaberta_por"], re["reaberta_perfil"]) == (autor, nome, perfil.value)
    assert re["atual"] is True and re["reenviada_por"] is None
    linha = client.get(f"{A}/meus", headers=aluno[1]).json[0]
    assert linha["observacao_correcao"] == MOTIVO["motivo"] and linha["reabertura"] == re
    decisoes = client.get(f"{cena.url}/aprovacoes", headers=aluno[1]).json
    assert [(d["reabertura"], d["professor_perfil"]) for d in decisoes] == [
        (False, "PROFESSOR"), (True, perfil.value),
    ]

    # o aluno corrige, reenvia e outro professor aprova: tudo continua visível
    assert client.patch(cena.url, json={"diagnostico": "novo"}, headers=aluno[1]).status_code == 200
    cena.enviar()
    re = cena.ver()["reabertura"]
    assert re["atual"] is False and re["reenviada_por"].startswith("Aluno") and re["reenviada_em"]
    cena.decidir(APROVADA, api.as_(PerfilUsuario.PROFESSOR)[1])
    re = cena.ver()["reabertura"]
    assert re["aprovada_por"] == autor and re["reaberta_por"] == nome
    assert cena.eventos() == ["CRIADA", "ENVIADA", "APROVADA", "REABERTA", "REENVIADA", "APROVADA"]
    historico = client.get(f"{cena.url}/historico", headers=aluno[1]).json
    assert historico[3]["usuario_perfil"] == perfil.value


def test_reabrir_de_novo_mostra_a_primeira_aprovacao_e_a_ultima_reabertura(api, cena):
    cena.aprovar()
    assert cena.ver()["reabertura"] is None
    autor = cena.ver()["ultima_decisao"]["professor_nome"]
    cena.reabrir()
    cena.enviar()
    cena.decidir(APROVADA, api.as_(PerfilUsuario.PROFESSOR)[1])
    assert cena.reabrir(api.as_(PerfilUsuario.ADMIN)[1]).status_code == 200
    re = cena.ver()["reabertura"]
    assert re["aprovada_por"] == autor and re["reaberta_perfil"] == "ADMIN"


def test_cancelar_reenvio_de_ficha_reaberta_mantem_a_reabertura(client, cena, aluno):
    cena.aprovar()
    cena.reabrir()
    cena.enviar()
    assert cena.cancelar().json["status"] == "CORRECAO_SOLICITADA"
    re = cena.ver()["reabertura"]
    assert re["atual"] is True and re["reenviada_em"] is None
    assert client.delete(cena.url, headers=aluno[1]).status_code == 400


@pytest.mark.parametrize("corpo", [{}, {"motivo": ""}, {"motivo": "   "}, {"motivo": "x" * 1001}])
def test_reabrir_exige_motivo(cena, corpo):
    cena.aprovar()
    assert cena.reabrir(corpo=corpo).status_code == 422
    assert cena.ver()["status"] == "APROVADA"


def test_reabrir_so_aprovada_e_so_professor_ou_coordenacao(cena, aluno, recepcao, admin):
    assert cena.reabrir(admin[1]).status_code == 409
    cena.enviar()
    assert cena.reabrir().status_code == 409
    cena.decidir(APROVADA)
    for h in (aluno[1], recepcao[1]):
        assert cena.reabrir(h).status_code == 403
    assert cena.reabrir().status_code == 200
    assert cena.reabrir().status_code == 409  # alguém já reabriu


def test_colega_nao_sabe_da_reabertura(client, api, cena, paciente):
    colega = api.as_(PerfilUsuario.ALUNO)[1]
    prontuario = f"/api/v1/pacientes/{paciente['paciente_id']}/prontuario"
    cena.aprovar()
    cena.reabrir()
    assert client.get(cena.url, headers=colega).status_code == 403
    linha = client.get(prontuario, headers=colega).json["atendimentos"][0]
    assert linha["reabertura"] is None and linha["observacao_correcao"] is None
    cena.enviar()
    cena.decidir(APROVADA)
    assert client.get(cena.url, headers=colega).json["reabertura"] is None
    assert cena.ver()["reabertura"] is not None


def test_coordenacao_lista_as_aprovadas(client, cena, admin, aluno, recepcao):
    cena.aprovar()
    r = client.get(f"{F}?status=APROVADA", headers=admin[1])
    assert r.status_code == 200 and [f["id"] for f in r.json] == [cena.fid]
    for h in (aluno[1], recepcao[1]):
        assert client.get(F, headers=h).status_code == 403


# --- travas ---------------------------------------------------------------------------
def test_sinais_e_odontograma_travam_fora_de_rascunho_e_correcao(client, cena, aluno):
    h, base = aluno[1], f"{A}/{cena.aid}"
    registro = {"numero_dente": 11, "face": "OCLUSAL", "condicao_id": 1}
    criados = {}

    def tentar(criar, mexer, apagar):
        s = client.post(f"{base}/sinais-vitais", json={"pulso": 80}, headers=h)
        o = client.post(f"{base}/odontograma/registros", json=registro, headers=h)
        assert (s.status_code, o.status_code) == (criar, criar), (s.json, o.json)
        if criar == 201:
            criados.update(s=s.json["id"], o=o.json["id"])
        urls = f"{base}/sinais-vitais/{criados['s']}", f"{base}/odontograma/registros/{criados['o']}"
        assert client.put(urls[0], json={"pulso": 70}, headers=h).status_code == mexer
        assert client.put(urls[1], json={"observacao": "x"}, headers=h).status_code == mexer
        if apagar is not None:
            for url in urls:
                assert client.delete(url, headers=h).status_code == apagar

    tentar(201, 200, None)
    cena.enviar()
    tentar(400, 400, 400)
    cena.decidir(CORRECAO)
    tentar(201, 200, None)
    cena.aprovar()
    tentar(400, 400, 400)
    cena.reabrir()
    tentar(201, 200, 204)


def test_ficha_ja_avaliada_nao_e_excluida_nem_em_rascunho(app, client, cena, aluno, professor):
    with app.app_context():
        db.session.add(Aprovacao(ficha_id=cena.fid, professor_id=professor[0].id,
                                 decisao=DecisaoAprovacao.CORRECAO_SOLICITADA, observacao="x"))
        db.session.commit()
    r = client.delete(cena.url, headers=aluno[1])
    assert r.status_code == 409 and "avaliada" in r.json["detail"]


def test_toda_mudanca_trava_a_ficha(app, client, cena, aluno, professor):
    """O SQLite dos testes ignora FOR UPDATE: confere que a consulta pede a trava."""
    travas = []

    def ver(estado):
        if estado.is_select and getattr(estado.statement, "_for_update_arg", None) is not None:
            travas.append(estado)

    def conferir(resposta, esperado=200):
        assert resposta.status_code == esperado and travas
        travas.clear()

    event.listen(db.session, "do_orm_execute", ver)
    try:
        h, hp = aluno[1], professor[1]
        conferir(client.patch(cena.url, json={"diagnostico": "x"}, headers=h))
        conferir(client.post(f"{A}/{cena.aid}/sinais-vitais", json={"pulso": 80}, headers=h), 201)
        conferir(client.patch(f"{cena.url}/submeter", headers=h))
        conferir(cena.cancelar())
        conferir(client.patch(f"{cena.url}/submeter", headers=h))
        conferir(client.post(f"{cena.url}/aprovacoes", json=APROVADA, headers=hp))
        conferir(cena.reabrir())
        conferir(client.delete(cena.url, headers=h), 400)
    finally:
        event.remove(db.session, "do_orm_execute", ver)


def test_datas_iguais_do_mysql_nao_confundem_a_reabertura(app, cena):
    cena.aprovar()
    cena.reabrir()
    with app.app_context():
        igual = datetime(2026, 1, 1)
        ficha = db.session.get(Ficha, cena.fid)
        ficha.enviada_em = igual
        for item in [*ficha.aprovacoes, *db.session.query(HistoricoStatusFicha).filter_by(ficha_id=cena.fid)]:
            item.criado_em = igual
        db.session.commit()
    re = cena.ver()["reabertura"]
    assert re["atual"] is True and re["reenviada_em"] is None
    assert cena.eventos() == ["CRIADA", "ENVIADA", "APROVADA", "REABERTA"]
