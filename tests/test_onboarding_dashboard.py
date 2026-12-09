"""Domínio institucional, convite/ativação de contas e dashboard da Coordenação."""
import re
from datetime import datetime

import pytest

from app.extensions import db
from app.integrations.mail import ConsoleMailer
from app.models import Atendimento, Ficha, PerfilUsuario
from app.utils.validators import is_institutional_email

A = "/api/v1/auth"
U = "/api/v1/usuarios"
DASH = "/api/v1/dashboard/coordenacao"
EMAIL = "123456@sempreuninassau.com.br"
DOMINIOS = ("sempreuninassau.com.br", "uninassau.edu.br")


def _convite(client, headers, **extra):
    body = {"nome": "Maria Souza", "email": EMAIL, "perfil": "ALUNO", "matricula": "123456"}
    return client.post(f"{U}/convites", json={**body, **extra}, headers=headers)


def _token_do_email() -> str:
    return re.search(r"convite=([\w-]+)", ConsoleMailer.outbox[-1].text).group(1)


def _ativar(client, token, email=EMAIL, senha="minhaSenha123"):
    return client.post(f"{A}/ativar-conta", json={"token": token, "email": email, "senha": senha})


# --- domínio institucional -------------------------------------------------------
def test_is_institutional_email():
    assert is_institutional_email("123@sempreuninassau.com.br", DOMINIOS)
    assert is_institutional_email("Ana@Aluno.SempreUninassau.com.br", DOMINIOS)
    assert not is_institutional_email("x@gmail.com", DOMINIOS)
    assert not is_institutional_email("x@sempreuninassau.com.br.evil.com", DOMINIOS)
    assert not is_institutional_email("x@evilsempreuninassau.com.br", DOMINIOS)
    assert not is_institutional_email("sem-arroba", DOMINIOS)


def test_recuperacao_recusa_email_fora_do_dominio_institucional(client):
    r = client.post(f"{A}/recuperar-senha", json={"email": "alguem@gmail.com"})
    assert r.status_code == 422 and r.json["errors"][0]["campo"] == "email"
    assert "institucional" in r.json["errors"][0]["mensagem"].lower()
    assert ConsoleMailer.outbox == []
    r = client.post(f"{A}/redefinir-senha",
                    json={"email": "alguem@gmail.com", "codigo": "123456", "nova_senha": "novaSenha123"})
    assert r.status_code == 422


def test_recuperacao_aceita_email_institucional(client, aluno):
    usuario, _ = aluno
    assert usuario.email.endswith("@sempreuninassau.com.br")
    assert client.post(f"{A}/recuperar-senha", json={"email": usuario.email.upper()}).status_code == 200
    assert ConsoleMailer.outbox[-1].to == usuario.email


# --- convite e ativação ---------------------------------------------------------------
def test_coordenacao_convida_e_usuario_ativa_a_conta(client, admin):
    r = _convite(client, admin[1])
    assert r.status_code == 201
    assert r.json["ativo"] is False and r.json["perfil"] == "ALUNO" and "senha" not in r.json

    convite = ConsoleMailer.outbox[-1]
    assert convite.to == EMAIL and "Ative sua conta" in convite.subject
    token = _token_do_email()
    assert client.post(f"{A}/login", json={"email": EMAIL, "senha": "qualquer123"}).status_code == 401

    assert _ativar(client, token).status_code == 200
    confirmacao = ConsoleMailer.outbox[-1]
    assert confirmacao.to == EMAIL and "Conta ativada com sucesso" in confirmacao.subject

    r = client.post(f"{A}/login", json={"email": EMAIL, "senha": "minhaSenha123"})
    assert r.status_code == 200 and r.json["usuario"]["ativo"] is True
    # o link é de uso único
    assert _ativar(client, token, senha="outraSenha123").status_code == 400


def test_convite_para_professor_e_perfis_nao_convidaveis(client, admin):
    r = _convite(client, admin[1], perfil="PROFESSOR", email="prof@uninassau.edu.br", matricula=None)
    assert r.status_code == 201
    for perfil in ("ADMIN", "RECEPCAO"):
        r = _convite(client, admin[1], perfil=perfil, email=f"{perfil.lower()}@uninassau.edu.br", matricula=None)
        assert r.status_code == 400


def test_convite_validacoes_e_permissoes(client, admin, aluno, professor):
    assert _convite(client, admin[1], email="fora@gmail.com").status_code == 422
    assert _convite(client, aluno[1]).status_code == 403
    assert _convite(client, professor[1]).status_code == 403
    assert client.post(f"{U}/convites", json={}).status_code == 401
    assert _convite(client, admin[1]).status_code == 201
    assert _convite(client, admin[1]).status_code == 409  # e-mail já cadastrado
    assert _convite(client, admin[1], email="outro@uninassau.edu.br").status_code == 409  # matrícula repetida


def test_ativacao_exige_o_email_do_convite_e_token_valido(client, admin):
    _convite(client, admin[1])
    token = _token_do_email()
    assert _ativar(client, token, email="999@sempreuninassau.com.br").status_code == 400
    assert _ativar(client, "x" * 43).status_code == 400
    assert _ativar(client, token, email="123456@gmail.com").status_code == 422
    assert _ativar(client, token, senha="curta").status_code == 422
    # o token continua válido após as tentativas erradas
    assert _ativar(client, token).status_code == 200


def test_convite_expirado(app, client, admin):
    app.config["ACTIVATION_INVITE_HOURS"] = -1
    _convite(client, admin[1])
    r = _ativar(client, _token_do_email())
    assert r.status_code == 400 and "expirado" in r.json["detail"]


@pytest.mark.parametrize("ativo", [True, False])
def test_mudanca_de_status_pela_coordenacao_cancela_o_convite(client, admin, ativo):
    uid = _convite(client, admin[1]).json["id"]
    token = _token_do_email()
    assert client.patch(f"{U}/{uid}/status", json={"ativo": ativo}, headers=admin[1]).status_code == 200
    assert _ativar(client, token).status_code == 400


def test_excluir_usuario_com_convite_pendente(client, admin):
    uid = _convite(client, admin[1]).json["id"]
    token = _token_do_email()
    assert client.delete(f"{U}/{uid}", headers=admin[1]).status_code == 204
    assert _ativar(client, token).status_code == 400


def test_falha_no_envio_nao_deixa_cadastro_pela_metade(client, admin, monkeypatch):
    from app.integrations.mail import MailError
    from app.services import convites

    def falha(_message):
        raise MailError("provedor fora do ar")

    monkeypatch.setattr(convites, "send_mail", falha)
    assert _convite(client, admin[1]).status_code == 502
    assert client.get(f"{U}?busca=123456", headers=admin[1]).json == []


def test_link_do_convite_aponta_para_o_frontend(app, client, admin):
    app.config["FRONTEND_BASE_URL"] = "https://clinica.exemplo.com/"
    _convite(client, admin[1])
    assert "https://clinica.exemplo.com/?convite=" in ConsoleMailer.outbox[-1].text


# --- dashboard ----------------------------------------------------------------------------
def test_dashboard_so_para_coordenacao(client, aluno, professor, recepcao, admin):
    assert client.get(DASH).status_code == 401
    for h in (aluno[1], professor[1], recepcao[1]):
        assert client.get(DASH, headers=h).status_code == 403
    assert client.get(DASH, headers=admin[1]).status_code == 200


def test_dashboard_indicadores_por_aluno_e_professor(client, admin, aluno, professor, paciente, especialidade_id):
    atendimentos = "/api/v1/atendimentos"
    fichas = "/api/v1/fichas"
    ha, hp = aluno[1], professor[1]
    corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}

    def nova_ficha():
        atendimento = client.post(atendimentos, json=corpo, headers=ha).json
        return atendimento, client.post(f"{atendimentos}/{atendimento['id']}/fichas/semiologia", headers=ha).json

    at1, f1 = nova_ficha()  # será aprovada
    client.patch(f"{fichas}/{f1['id']}/submeter", headers=ha)
    _, f2 = nova_ficha()    # correção solicitada
    client.patch(f"{fichas}/{f2['id']}/submeter", headers=ha)
    nova_ficha()            # rascunho (só pode haver um por paciente)
    client.post(f"{fichas}/{f1['id']}/aprovacoes", json={"decisao": "APROVADA"}, headers=hp)
    client.post(f"{fichas}/{f2['id']}/aprovacoes",
                json={"decisao": "CORRECAO_SOLICITADA", "observacao": "Revisar"}, headers=hp)
    assert client.patch(f"{atendimentos}/{at1['id']}/finalizar", headers=ha).status_code == 200

    r = client.get(DASH, headers=admin[1])
    assert r.status_code == 200
    a = next(x for x in r.json["alunos"] if x["id"] == aluno[0].id)
    assert (a["atendimentos_total"], a["atendimentos_em_andamento"], a["atendimentos_finalizados"]) == (3, 2, 1)
    assert a["fichas"] == {"rascunho": 1, "aguardando_aprovacao": 0, "correcao_solicitada": 1, "aprovada": 1}
    p = next(x for x in r.json["professores"] if x["id"] == professor[0].id)
    assert (p["avaliacoes_total"], p["fichas_aprovadas"], p["correcoes_solicitadas"]) == (2, 1, 1)
    assert p["ultima_avaliacao_em"] is not None


def test_dashboard_lista_apenas_usuarios_ativos_inclusive_sem_atividade(client, api, admin):
    api.user(PerfilUsuario.ALUNO, ativo=False)
    ativo = api.user(PerfilUsuario.ALUNO)
    r = client.get(DASH, headers=admin[1]).json
    assert [x["id"] for x in r["alunos"]] == [ativo.id]
    assert r["alunos"][0]["atendimentos_total"] == 0 and r["professores"] == []


def test_dashboard_filtra_por_periodo(app, client, admin, aluno, professor, paciente, especialidade_id):
    ha, hp, h = aluno[1], professor[1], admin[1]
    corpo = {"prontuario_id": paciente["prontuario_id"], "especialidade_id": especialidade_id}
    ids = []
    for _ in range(2):
        aid = client.post("/api/v1/atendimentos", json=corpo, headers=ha).json["id"]
        fid = client.post(f"/api/v1/atendimentos/{aid}/fichas/semiologia", headers=ha).json["id"]
        client.patch(f"/api/v1/fichas/{fid}/submeter", headers=ha)
        client.post(f"/api/v1/fichas/{fid}/aprovacoes", json={"decisao": "APROVADA"}, headers=hp)
        ids.append((aid, fid))
    with app.app_context():
        antigo = datetime(2020, 1, 1)
        db.session.get(Atendimento, ids[0][0]).iniciado_em = antigo
        ficha = db.session.get(Ficha, ids[0][1])
        ficha.criada_em = antigo
        ficha.aprovacoes[0].criado_em = antigo
        db.session.commit()

    def numeros(url):
        r = client.get(url, headers=h).json
        a = next(x for x in r["alunos"] if x["id"] == aluno[0].id)
        p = next(x for x in r["professores"] if x["id"] == professor[0].id)
        return a["atendimentos_total"], a["fichas"]["aprovada"], p["avaliacoes_total"]

    assert numeros(DASH) == (2, 2, 2)
    assert "desde" not in client.get(DASH, headers=h).json  # sem filtro, a resposta é a de sempre
    assert numeros(f"{DASH}?desde=2025-01-01T03:00:00Z") == (1, 1, 1)
    assert client.get(f"{DASH}?desde=2025-01-01T00:00:00-03:00", headers=h).json["desde"] == "2025-01-01T03:00:00"
    # o instante exato do início entra
    assert numeros(f"{DASH}?desde=2020-01-01T00:00:00Z") == (2, 2, 2)
    assert client.get(f"{DASH}?desde=ontem", headers=h).status_code == 422
