"""Documentos e exames anexados ao prontuário (PDF, JPG, PNG, Word)."""
import hashlib
import io
import zipfile

import pytest

from app.models import PerfilUsuario

P, A, F = "/api/v1/prontuarios", "/api/v1/atendimentos", "/api/v1/fichas"
D = "/api/v1/documentos"
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
JPG = b"\xff\xd8\xff\xe0" + b"0" * 32


def docx(extra=None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("word/document.xml", "<w:document/>")
        for nome in extra or []:
            zf.writestr(nome, "x")
    return buf.getvalue()


def envia(client, headers, prontuario, conteudo=PDF, nome="exame.pdf", **campos):
    dados = {"tipo": "EXAME", "titulo": "Radiografia panorâmica", **campos}
    dados["arquivo"] = (io.BytesIO(conteudo), nome)
    return client.post(f"{P}/{prontuario}/documentos", data=dados, headers=headers, content_type="multipart/form-data")


@pytest.fixture()
def pront(paciente):
    return paciente["prontuario_id"]


@pytest.fixture()
def atendimento(client, aluno, pront, especialidade_id):
    r = client.post(A, json={"prontuario_id": pront, "especialidade_id": especialidade_id}, headers=aluno[1])
    return r.json["id"]


@pytest.mark.parametrize("conteudo,nome,mime", [
    (PDF, "laudo.pdf", "application/pdf"),
    (PNG, "foto.png", "image/png"),
    (JPG, "foto.jpg", "image/jpeg"),
    (docx(), "termo.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
])
def test_envia_formatos_aceitos(client, aluno, pront, conteudo, nome, mime):
    r = envia(client, aluno[1], pront, conteudo, nome, assinado_por="Maria Oliveira", data_documento="2026-05-01")
    assert r.status_code == 201, r.json
    assert r.json["mime_type"] == mime and r.json["tamanho"] == len(conteudo)
    assert r.json["nome_arquivo"].endswith(nome[-4:]) and r.json["assinado_por"] == "Maria Oliveira"
    assert r.json["enviado_por"] and "conteudo" not in r.json and "sha256" not in r.json
    baixado = client.get(f"{D}/{r.json['id']}/arquivo", headers=aluno[1])
    assert baixado.status_code == 200 and baixado.data == conteudo
    assert baixado.headers["X-Content-Type-Options"] == "nosniff"
    assert "no-store" in baixado.headers["Cache-Control"] and "attachment" in baixado.headers["Content-Disposition"]


def test_guarda_o_hash(app, client, aluno, pront):
    from app.extensions import db
    from app.models import DocumentoProntuario
    doc_id = envia(client, aluno[1], pront).json["id"]
    with app.app_context():
        assert db.session.get(DocumentoProntuario, doc_id).sha256 == hashlib.sha256(PDF).hexdigest()


def test_recusa_conteudo_falso_macro_e_vazio(client, aluno, pront):
    assert envia(client, aluno[1], pront, b"MZ executavel", "virus.pdf").status_code == 415
    assert envia(client, aluno[1], pront, b"<html></html>", "x.png").status_code == 415
    assert envia(client, aluno[1], pront, docx(["word/vbaProject.bin"]), "m.docx").status_code == 415
    assert envia(client, aluno[1], pront, b"PK\x03\x04quebrado", "q.docx").status_code == 415
    assert envia(client, aluno[1], pront, b"", "vazio.pdf").status_code == 422


def test_limite_de_tamanho(app, client, aluno, pront):
    app.config["DOCUMENT_MAX_BYTES"] = 100
    assert envia(client, aluno[1], pront, PDF + b"0" * 200).status_code == 413
    app.config["DOCUMENT_MAX_BYTES"] = 5 * 1024 * 1024
    assert envia(client, aluno[1], pront, PDF).status_code == 201


def test_campos_obrigatorios(client, aluno, pront):
    r = client.post(f"{P}/{pront}/documentos", data={"tipo": "EXAME", "titulo": "Sem arquivo"},
                    headers=aluno[1], content_type="multipart/form-data")
    assert r.status_code == 422
    r = envia(client, aluno[1], pront, tipo="OUTRO")
    assert r.status_code == 422
    assert client.post(f"{P}/999/documentos", headers=aluno[1]).status_code in (404, 422)
    assert envia(client, aluno[1], 99999).status_code == 404


def test_nome_do_arquivo_e_higienizado(client, aluno, pront):
    r = envia(client, aluno[1], pront, PDF, "../../etc/pa ssw§d.exe")
    assert r.status_code == 201 and r.json["nome_arquivo"] == "pa_sswd.pdf"


# --- permissões ------------------------------------------------------------------
def test_perfis_com_acesso(client, api, aluno, professor, admin, recepcao, pront):
    rt = api.as_(PerfilUsuario.RESPONSAVEL_TECNICA)
    for quem in (aluno, professor, admin, rt):
        assert envia(client, quem[1], pront).status_code == 201
        assert client.get(f"{P}/{pront}/documentos", headers=quem[1]).status_code == 200
    assert envia(client, recepcao[1], pront).status_code == 403
    assert client.get(f"{P}/{pront}/documentos", headers=recepcao[1]).status_code == 403
    doc = envia(client, aluno[1], pront).json["id"]
    assert client.get(f"{D}/{doc}/arquivo", headers=recepcao[1]).status_code == 403
    assert client.get(f"{P}/{pront}/documentos").status_code == 401


def test_lista_mais_novo_primeiro(client, aluno, pront):
    a = envia(client, aluno[1], pront, titulo="Primeiro").json["id"]
    b = envia(client, aluno[1], pront, titulo="Segundo").json["id"]
    lista = client.get(f"{P}/{pront}/documentos", headers=aluno[1]).json["documentos"]
    assert [d["id"] for d in lista] == [b, a]


# --- vínculo com atendimento e visibilidade ------------------------------------------------
def test_aluno_vincula_ao_proprio_atendimento(client, api, aluno, pront, atendimento):
    assert envia(client, aluno[1], pront, atendimento_id=atendimento).json["atendimento_id"] == atendimento
    outro = api.as_(PerfilUsuario.ALUNO)
    assert envia(client, outro[1], pront, atendimento_id=atendimento).status_code == 403
    assert envia(client, aluno[1], pront, atendimento_id=999999).status_code == 422


def test_atendimento_de_outro_prontuario(client, aluno, pront, atendimento):
    outro = client.post("/api/v1/pacientes", json={"nome_completo": "Outro Paciente"}, headers=aluno[1]).json
    assert envia(client, aluno[1], outro["prontuario_id"], atendimento_id=atendimento).status_code == 422


def test_ficha_enviada_bloqueia_vinculo_novo(client, aluno, pront, atendimento):
    ficha = client.post(f"{A}/{atendimento}/fichas/semiologia", headers=aluno[1]).json["id"]
    client.patch(f"{F}/{ficha}/submeter", headers=aluno[1])
    r = envia(client, aluno[1], pront, atendimento_id=atendimento)
    assert r.status_code == 409 and "prontuário" in r.json["detail"]
    assert envia(client, aluno[1], pront).status_code == 201  # sem vínculo, segue valendo


def test_documento_de_atendimento_escondido_nao_aparece(client, api, aluno, professor, pront, atendimento):
    doc = envia(client, aluno[1], pront, atendimento_id=atendimento).json["id"]
    livre = envia(client, aluno[1], pront).json["id"]
    colega = api.as_(PerfilUsuario.ALUNO)
    # o atendimento está em rascunho: colega e professor não o enxergam
    for quem in (colega, professor):
        ids = [d["id"] for d in client.get(f"{P}/{pront}/documentos", headers=quem[1]).json["documentos"]]
        assert ids == [livre]
        assert client.get(f"{D}/{doc}/arquivo", headers=quem[1]).status_code == 404
    ids = [d["id"] for d in client.get(f"{P}/{pront}/documentos", headers=aluno[1]).json["documentos"]]
    assert set(ids) == {doc, livre}


# --- remoção lógica -------------------------------------------------------------------
def test_remocao_exige_motivo_e_esconde(client, aluno, pront):
    doc = envia(client, aluno[1], pront).json["id"]
    assert client.delete(f"{D}/{doc}", json={"motivo": "curto"}, headers=aluno[1]).status_code == 422
    assert client.delete(f"{D}/{doc}", json={"motivo": "Enviado no prontuário errado"}, headers=aluno[1]).status_code == 204
    assert client.get(f"{P}/{pront}/documentos", headers=aluno[1]).json["documentos"] == []
    assert client.get(f"{D}/{doc}/arquivo", headers=aluno[1]).status_code == 404
    assert client.delete(f"{D}/{doc}", json={"motivo": "Enviado no prontuário errado"}, headers=aluno[1]).status_code == 404


def test_quem_pode_remover(client, api, aluno, professor, admin, pront):
    rt = api.as_(PerfilUsuario.RESPONSAVEL_TECNICA)
    motivo = {"motivo": "Documento enviado por engano"}
    doc = envia(client, aluno[1], pront).json["id"]
    outro = api.as_(PerfilUsuario.ALUNO)
    assert client.delete(f"{D}/{doc}", json=motivo, headers=outro[1]).status_code == 403
    assert client.delete(f"{D}/{doc}", json=motivo, headers=professor[1]).status_code == 403
    assert client.delete(f"{D}/{doc}", json=motivo, headers=rt[1]).status_code == 204
    doc2 = envia(client, aluno[1], pront).json["id"]
    assert client.delete(f"{D}/{doc2}", json=motivo, headers=admin[1]).status_code == 204
    doc3 = envia(client, professor[1], pront).json["id"]
    assert client.delete(f"{D}/{doc3}", json=motivo, headers=professor[1]).status_code == 204


def test_aluno_nao_remove_documento_de_ficha_enviada(client, aluno, admin, pront, atendimento):
    doc = envia(client, aluno[1], pront, atendimento_id=atendimento).json["id"]
    ficha = client.post(f"{A}/{atendimento}/fichas/semiologia", headers=aluno[1]).json["id"]
    client.patch(f"{F}/{ficha}/submeter", headers=aluno[1])
    motivo = {"motivo": "Documento enviado por engano"}
    r = client.delete(f"{D}/{doc}", json=motivo, headers=aluno[1])
    assert r.status_code == 409 and "Coordenação" in r.json["detail"]
    assert client.delete(f"{D}/{doc}", json=motivo, headers=admin[1]).status_code == 204
