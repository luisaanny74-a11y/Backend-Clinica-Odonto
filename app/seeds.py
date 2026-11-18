"""Dados iniciais idempotentes (rodar quantas vezes quiser): `flask seed`."""
from __future__ import annotations

from app import database
from app.extensions import db
from app.models import (
    CondicaoMedica,
    CondicaoOdontologica,
    Especialidade,
    PerfilUsuario,
    Prontuario,
    Usuario,
)
from app.repositories.atendimentos import EspecialidadeRepository
from app.repositories.pacientes import CondicaoMedicaRepository, PacienteRepository
from app.repositories.odontograma import CondicaoOdontologicaRepository
from app.repositories.usuarios import UsuarioRepository
from app.security.passwords import hash_password, verify_password

TEST_USERS = (
    ("Aluno de Teste", "aluno@uninassau.edu.br", "aluno123", "TESTE-ALUNO", PerfilUsuario.ALUNO),
    ("Professor de Teste", "professor@uninassau.edu.br", "professor123", "TESTE-PROF", PerfilUsuario.PROFESSOR),
    ("Recepção de Teste", "recepcao@uninassau.edu.br", "recepcao123", "TESTE-REC", PerfilUsuario.RECEPCAO),
    ("Coordenadora de Teste", "coordenadora@uninassau.edu.br", "admin123", "TESTE-COORDENADORA", PerfilUsuario.ADMIN),
)

CONDICOES_MEDICAS = (
    "Diabetes", "Hipertensão arterial", "Cardiopatia", "Asma", "Epilepsia", "Hepatite",
    "HIV/AIDS", "Tuberculose", "Doença renal", "Distúrbio de coagulação", "Gestante",
    "Lactante", "Osteoporose", "Câncer", "Febre reumática",
)

CONDICOES_ODONTOLOGICAS = (
    ("HIGIDO", "Hígido"), ("CARIE", "Cárie"), ("RESTAURACAO", "Restauração"),
    ("AUSENTE", "Ausente"), ("EXTRACAO_INDICADA", "Extração indicada"), ("COROA", "Coroa protética"),
    ("IMPLANTE", "Implante"), ("ENDODONTIA", "Tratamento endodôntico"), ("FRATURA", "Fratura"),
    ("SELANTE", "Selante"), ("RAIZ_RESIDUAL", "Raiz residual"), ("NAO_ERUPCIONADO", "Não erupcionado"),
    ("PROTESE", "Prótese"), ("MANCHA_BRANCA", "Mancha branca"),
)


def seed_initial_specialty() -> bool:
    """Garante a Semiologia sem fixar o ID (gerado pelo banco)."""
    if EspecialidadeRepository().get_by_nome("Semiologia") is not None:
        return False
    db.session.add(Especialidade(nome="Semiologia", ativo=True))
    database.commit()
    return True


def seed_catalogs() -> int:
    created = 0
    medicas, odonto = CondicaoMedicaRepository(), CondicaoOdontologicaRepository()
    for nome in CONDICOES_MEDICAS:
        if medicas.get_by_nome(nome) is None:
            db.session.add(CondicaoMedica(nome=nome))
            created += 1
    for codigo, nome in CONDICOES_ODONTOLOGICAS:
        if odonto.get_by_codigo(codigo) is None:
            db.session.add(CondicaoOdontologica(codigo=codigo, nome=nome, ativo=True))
            created += 1
    if created:
        database.commit()
    return created


def ensure_patient_records() -> int:
    """Cria o prontuário 1:1 de pacientes legados que ainda não têm um."""
    patients = PacienteRepository().list_without_prontuario()
    if not patients:
        return 0
    db.session.add_all([Prontuario(paciente_id=p.id) for p in patients])
    database.commit()
    return len(patients)


def seed_test_users() -> int:
    """Contas locais de teste (NUNCA em produção). Sincroniza senha e status ativo."""
    usuarios = UsuarioRepository()
    changed = 0
    for nome, email, senha, matricula, perfil in TEST_USERS:
        existing = usuarios.get_by_email(email)
        if existing is not None:
            if not verify_password(senha, existing.senha_hash) or not existing.ativo:
                existing.senha_hash = hash_password(senha)
                existing.ativo = True
                changed += 1
            continue
        if usuarios.get_by_matricula(matricula) is not None:
            continue  # preserva instalações que já usam essa matrícula
        db.session.add(
            Usuario(nome=nome, email=email, senha_hash=hash_password(senha), matricula=matricula, perfil=perfil, ativo=True)
        )
        changed += 1
    if changed:
        database.commit()
    return changed
