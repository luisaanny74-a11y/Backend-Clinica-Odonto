import pytest
from openapi_spec_validator import validate

from app import seeds
from app.docs.openapi import build_spec
from app.models import StatusFicha as S
from app.services import ficha_workflow as wf
from app.utils.validators import is_valid_cpf, is_valid_tooth


def test_openapi_gerado_e_valido(app, client):
    spec = build_spec(app)
    validate(spec)
    ops = {(m.upper(), p) for p, item in spec["paths"].items() for m in item}
    for esperado in [
        ("POST", "/api/v1/auth/login"), ("POST", "/api/v1/auth/logout"), ("POST", "/api/v1/auth/registro"),
        ("POST", "/api/v1/auth/recuperar-senha"), ("GET", "/api/v1/usuarios/me"),
        ("PATCH", "/api/v1/fichas/{ficha_id}/submeter"), ("GET", "/api/v1/prontuarios/{prontuario_id}/odontograma"),
        ("DELETE", "/api/v1/pacientes/{paciente_id}"), ("PUT", "/api/v1/pacientes/{paciente_id}"),
    ]:
        assert esperado in ops, esperado
    assert client.get("/openapi.json").status_code == 200 and client.get("/docs").status_code == 200


def test_docs_podem_ser_desligadas(monkeypatch):
    from app import create_app
    from app.config import TestingConfig
    monkeypatch.setattr(TestingConfig, "ENABLE_DOCS", False)
    assert create_app("testing").test_client().get("/docs").status_code == 404


def test_erros_sempre_em_json(client, aluno):
    r = client.get("/api/v1/nao-existe")
    assert r.status_code == 404 and r.json == {"detail": "Recurso não encontrado."}
    r = client.delete("/api/v1/usuarios/me", headers=aluno[1])
    assert r.status_code == 405 and "detail" in r.json
    r = client.post("/api/v1/auth/login", data="{quebrado", content_type="application/json")
    assert r.status_code == 400 and "JSON" in r.json["detail"]
    r = client.post("/api/v1/auth/login", json=[1, 2])
    assert r.status_code == 422


def test_erro_inesperado_vira_500_sem_vazar_detalhes(app, client, aluno, monkeypatch):
    from app.services.pacientes import PacienteService
    monkeypatch.setattr(PacienteService, "search", lambda *_: (_ for _ in ()).throw(RuntimeError("segredo interno")))
    app.config["PROPAGATE_EXCEPTIONS"] = False
    r = client.get("/api/v1/pacientes", headers=aluno[1])
    assert r.status_code == 500 and r.json == {"detail": "Erro interno do servidor."}


def test_cors_liberado_para_o_flutter_web(client):
    r = client.options("/api/v1/auth/login", headers={"Origin": "http://localhost:5000", "Access-Control-Request-Method": "POST",
                                                      "Access-Control-Request-Headers": "authorization,content-type"})
    assert r.headers["Access-Control-Allow-Origin"] in ("*", "http://localhost:5000")


def test_maquina_de_estados_da_ficha():
    assert wf.can_transition(S.RASCUNHO, S.AGUARDANDO_APROVACAO)
    assert wf.can_transition(S.AGUARDANDO_APROVACAO, S.APROVADA)
    assert wf.can_transition(S.CORRECAO_SOLICITADA, S.AGUARDANDO_APROVACAO)
    for atual, novo in [(S.RASCUNHO, S.APROVADA), (S.APROVADA, S.RASCUNHO), (S.APROVADA, S.AGUARDANDO_APROVACAO),
                        (S.RASCUNHO, S.CORRECAO_SOLICITADA), (S.CORRECAO_SOLICITADA, S.APROVADA)]:
        assert not wf.can_transition(atual, novo)
    assert wf.is_editable(S.RASCUNHO) and wf.is_editable(S.CORRECAO_SOLICITADA)
    assert not wf.is_editable(S.AGUARDANDO_APROVACAO) and not wf.is_editable(S.APROVADA)


def test_validadores():
    assert is_valid_cpf("52998224725") and not is_valid_cpf("12345678901") and not is_valid_cpf("11111111111")
    assert is_valid_tooth(36) and is_valid_tooth(55) and not is_valid_tooth(19) and not is_valid_tooth(56)


def test_seeds_sao_idempotentes(app):
    with app.app_context():
        assert seeds.seed_initial_specialty() is False       # já criada pela fixture
        assert seeds.seed_catalogs() == 0
        assert seeds.seed_test_users() == len(seeds.TEST_USERS)
        assert seeds.seed_test_users() == 0
        assert seeds.ensure_patient_records() == 0


def test_conta_de_teste_coordenadora_usa_o_login_esperado():
    conta = next(u for u in seeds.TEST_USERS if u[1] == "coordenadora@uninassau.edu.br")
    assert conta[2] == "admin123" and conta[4].value == "ADMIN"


def test_seed_cria_prontuario_para_paciente_legado(app):
    from app.extensions import db
    from app.models import Paciente
    with app.app_context():
        db.session.add(Paciente(nome_completo="Legado Sem Prontuario"))
        db.session.commit()
        assert seeds.ensure_patient_records() == 1
        assert seeds.ensure_patient_records() == 0


def test_producao_exige_secret_key_forte(monkeypatch):
    from app import create_app
    from app.config import ProductionConfig
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "fraca")
    with pytest.raises(RuntimeError):
        create_app("production")


def test_banco_sem_tabelas_responde_503_com_orientacao_em_vez_de_500(app, client):
    from app.extensions import db
    with app.app_context():
        db.drop_all()
    r = client.post("/api/v1/auth/login", json={"email": "aluno@uninassau.edu.br", "senha": "aluno123"})
    assert r.status_code == 503 and r.json["detail"]
    h = client.get("/health")
    assert h.status_code == 503 and h.json["database"] == "erro"


def test_health_com_banco_ok(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json["database"] == "ok"


def test_describe_db_error_traduz_codigos_do_mysql():
    from sqlalchemy.exc import ProgrammingError
    from app.errors import describe_db_error

    class Orig(Exception):
        pass

    exc = ProgrammingError("SELECT 1", {}, Orig(1146, "Table doesn't exist"))
    assert "bootstrap" in describe_db_error(exc)
    assert "bootstrap" not in describe_db_error(exc, verbose=False)


def test_contas_de_teste_do_enunciado():
    contas = {u[1]: (u[2], u[4].value) for u in seeds.TEST_USERS}
    assert contas == {
        "aluno@uninassau.edu.br": ("aluno123", "ALUNO"),
        "professor@uninassau.edu.br": ("professor123", "PROFESSOR"),
        "recepcao@uninassau.edu.br": ("recepcao123", "RECEPCAO"),
        "coordenadora@uninassau.edu.br": ("admin123", "ADMIN"),
    }


def test_bootstrap_cria_contas_que_conseguem_logar(app, client):
    from app.bootstrap import ensure_recepcao_profile
    from app.extensions import db
    with app.app_context():
        seeds.seed_test_users()
        assert ensure_recepcao_profile() is False  # SQLite: nada a fazer
    for email, senha, _ in [(u[1], u[2], u[4]) for u in seeds.TEST_USERS]:
        assert client.post("/api/v1/auth/login", json={"email": email, "senha": senha}).status_code == 200
