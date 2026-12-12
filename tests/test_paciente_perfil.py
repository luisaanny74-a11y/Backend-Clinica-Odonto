"""Paciente: nome social, pronomes e foto de perfil."""
import io

from app.models import PerfilUsuario

P = "/api/v1/pacientes"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
JPG = b"\xff\xd8\xff\xe0" + b"0" * 64


def foto(client, headers, pid, conteudo=PNG, nome="foto.png"):
    return client.put(f"{P}/{pid}/foto", data={"arquivo": (io.BytesIO(conteudo), nome)}, headers=headers,
                      content_type="multipart/form-data")


def test_nome_social_e_pronomes(client, aluno):
    h = aluno[1]
    r = client.post(P, json={"nome_completo": "Joana da Silva", "nome_social": "João", "pronomes": "Ele/Dele"}, headers=h)
    assert r.status_code == 201
    paciente = client.get(f"{P}/{r.json['paciente_id']}", headers=h).json
    assert paciente["nome_completo"] == "Joana da Silva" and paciente["nome_social"] == "João"
    assert paciente["nome_exibicao"] == "João" and paciente["pronomes"] == "Ele/Dele" and paciente["tem_foto"] is False
    sem_social = client.post(P, json={"nome_completo": "Maria Souza"}, headers=h).json["paciente_id"]
    assert client.get(f"{P}/{sem_social}", headers=h).json["nome_exibicao"] == "Maria Souza"


def test_pronomes_outro_com_complemento(client, aluno):
    h = aluno[1]
    pid = client.post(P, json={"nome_completo": "Paciente Teste", "pronomes": "Outro", "pronomes_outro": "Ile/Dile"},
                      headers=h).json["paciente_id"]
    assert client.get(f"{P}/{pid}", headers=h).json["pronomes_outro"] == "Ile/Dile"
    # trocar para uma opção pronta limpa o complemento
    r = client.put(f"{P}/{pid}", json={"pronomes": "Ela/Dela"}, headers=h)
    assert r.status_code == 200 and r.json["pronomes"] == "Ela/Dela" and r.json["pronomes_outro"] is None
    # complemento sem "Outro" não é guardado
    r = client.put(f"{P}/{pid}", json={"pronomes_outro": "qualquer"}, headers=h)
    assert r.json["pronomes_outro"] is None
    bad = client.post(P, json={"nome_completo": "Paciente Teste", "pronomes": "xyz"}, headers=h)
    assert bad.status_code == 422 and bad.json["errors"][0]["campo"] == "pronomes"


def test_busca_acha_pelo_nome_social(client, aluno):
    h = aluno[1]
    client.post(P, json={"nome_completo": "Joana da Silva", "nome_social": "Joãozinho"}, headers=h)
    assert [x["nome_completo"] for x in client.get(f"{P}?busca=zinho", headers=h).json] == ["Joana da Silva"]


def test_foto_envio_troca_e_download(client, aluno, paciente):
    h, pid = aluno[1], paciente["paciente_id"]
    assert client.get(f"{P}/{pid}/foto", headers=h).status_code == 404
    r = foto(client, h, pid)
    assert r.status_code == 200 and r.json["mime_type"] == "image/png" and r.json["tamanho"] == len(PNG)
    baixada = client.get(f"{P}/{pid}/foto", headers=h)
    assert baixada.status_code == 200 and baixada.data == PNG and baixada.mimetype == "image/png"
    assert baixada.headers["X-Content-Type-Options"] == "nosniff" and "no-store" in baixada.headers["Cache-Control"]
    dados = client.get(f"{P}/{pid}", headers=h).json
    assert dados["tem_foto"] is True and dados["foto_atualizada_em"]
    assert foto(client, h, pid, JPG, "nova.jpg").json["mime_type"] == "image/jpeg"  # troca
    assert client.get(f"{P}/{pid}/foto", headers=h).data == JPG
    assert [x["tem_foto"] for x in client.get(P, headers=h).json] == [True]


def test_foto_recusa_arquivo_invalido(client, app, aluno, paciente):
    h, pid = aluno[1], paciente["paciente_id"]
    assert foto(client, h, pid, b"%PDF-1.4 x", "doc.pdf").status_code == 415
    assert foto(client, h, pid, b"<html>", "x.png").status_code == 415
    assert foto(client, h, pid, b"", "vazia.png").status_code == 422
    app.config["PHOTO_MAX_BYTES"] = 50
    assert foto(client, h, pid).status_code == 413
    assert client.put(f"{P}/{pid}/foto", headers=h, content_type="multipart/form-data", data={}).status_code == 422
    assert foto(client, h, 9999).status_code == 404


def test_foto_permissoes_e_remocao(client, api, aluno, professor, recepcao, paciente):
    pid = paciente["paciente_id"]
    assert foto(client, recepcao[1], pid).status_code == 200  # recepção cadastra paciente
    assert foto(client, professor[1], pid).status_code == 403
    assert client.get(f"{P}/{pid}/foto", headers=professor[1]).status_code == 200  # mas pode ver
    assert client.get(f"{P}/{pid}/foto").status_code == 401
    rt = api.as_(PerfilUsuario.RESPONSAVEL_TECNICA)
    assert client.delete(f"{P}/{pid}/foto", headers=professor[1]).status_code == 403
    assert client.delete(f"{P}/{pid}/foto", headers=rt[1]).status_code == 204
    assert client.get(f"{P}/{pid}/foto", headers=aluno[1]).status_code == 404
    assert client.delete(f"{P}/{pid}/foto", headers=rt[1]).status_code == 404


def test_excluir_paciente_leva_a_foto(client, app, api, paciente):
    from app.extensions import db
    from app.models import PacienteFoto

    rt = api.as_(PerfilUsuario.RESPONSAVEL_TECNICA)
    pid = paciente["paciente_id"]
    foto(client, rt[1], pid)
    assert client.delete(f"{P}/{pid}", headers=rt[1]).status_code == 204
    with app.app_context():
        assert db.session.query(PacienteFoto).count() == 0
