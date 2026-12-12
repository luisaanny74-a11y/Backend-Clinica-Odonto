from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload, undefer

from app.extensions import db
from app.models import (
    Alergia,
    Aprovacao,
    Atendimento,
    CondicaoMedica,
    PacienteFoto,
    Ficha,
    MedicamentoPaciente,
    Paciente,
    PacienteCondicaoMedica,
    Prontuario,
)
from app.repositories.base import BaseRepository


class PacienteRepository(BaseRepository[Paciente]):
    model = Paciente

    def get_with_prontuario(self, id_: int) -> Paciente | None:
        return db.session.scalar(
            select(Paciente).options(selectinload(Paciente.prontuario)).where(Paciente.id == id_)
        )

    def get_by_cpf(self, cpf: str) -> Paciente | None:
        return db.session.scalar(select(Paciente).where(Paciente.cpf == cpf))

    def search(self, *, busca: str | None = None, cpf: str | None = None) -> list[Paciente]:
        stmt = select(Paciente).options(selectinload(Paciente.prontuario), selectinload(Paciente.foto)).order_by(Paciente.nome_completo, Paciente.id)
        if cpf:
            stmt = stmt.where(Paciente.cpf == cpf)
        elif busca:
            filtro = Paciente.nome_completo.ilike(f"%{busca}%") | Paciente.nome_social.ilike(f"%{busca}%")
            if busca.isascii() and busca.isdigit():  # código do prontuário (ex.: 000012)
                filtro = filtro | Paciente.prontuario.has(Prontuario.id == int(busca))
            stmt = stmt.where(filtro)
        return list(db.session.scalars(stmt))

    def get_foto(self, paciente_id: int):
        return db.session.scalar(
            select(PacienteFoto).where(PacienteFoto.paciente_id == paciente_id).options(undefer(PacienteFoto.conteudo))
        )

    def add_foto(self, foto):
        db.session.add(foto)
        return foto

    def list_without_prontuario(self) -> list[Paciente]:
        return list(
            db.session.scalars(
                select(Paciente).outerjoin(Prontuario, Paciente.id == Prontuario.paciente_id).where(Prontuario.id.is_(None))
            )
        )


class ProntuarioRepository(BaseRepository[Prontuario]):
    model = Prontuario

    def get_by_paciente(self, paciente_id: int) -> Prontuario | None:
        """Prontuário com tudo que a visão clínica agregada precisa (evita N+1)."""
        return db.session.scalar(
            select(Prontuario)
            .where(Prontuario.paciente_id == paciente_id)
            .options(
                selectinload(Prontuario.paciente).selectinload(Paciente.prontuario),
                selectinload(Prontuario.paciente)
                .selectinload(Paciente.condicoes_medicas)
                .selectinload(PacienteCondicaoMedica.condicao),
                selectinload(Prontuario.paciente).selectinload(Paciente.alergias),
                selectinload(Prontuario.paciente).selectinload(Paciente.medicamentos),
                selectinload(Prontuario.atendimentos).selectinload(Atendimento.especialidade),
                selectinload(Prontuario.atendimentos).selectinload(Atendimento.aluno),
                selectinload(Prontuario.atendimentos)
                .selectinload(Atendimento.fichas)
                .selectinload(Ficha.aprovacoes)
                .selectinload(Aprovacao.professor),
                selectinload(Prontuario.atendimentos)
                .selectinload(Atendimento.fichas)
                .selectinload(Ficha.semiologia),
            )
        )


class AlergiaRepository(BaseRepository[Alergia]):
    model = Alergia

    def list_by_paciente(self, paciente_id: int, *, incluir_inativas: bool = False) -> list[Alergia]:
        stmt = select(Alergia).where(Alergia.paciente_id == paciente_id).order_by(Alergia.id)
        if not incluir_inativas:
            stmt = stmt.where(Alergia.ativa.is_(True))
        return list(db.session.scalars(stmt))

    def get_of_paciente(self, paciente_id: int, alergia_id: int) -> Alergia | None:
        return db.session.scalar(
            select(Alergia).where(Alergia.id == alergia_id, Alergia.paciente_id == paciente_id)
        )


class MedicamentoRepository(BaseRepository[MedicamentoPaciente]):
    model = MedicamentoPaciente

    def list_by_paciente(self, paciente_id: int, *, incluir_inativos: bool = False) -> list[MedicamentoPaciente]:
        stmt = (
            select(MedicamentoPaciente)
            .where(MedicamentoPaciente.paciente_id == paciente_id)
            .order_by(MedicamentoPaciente.id)
        )
        if not incluir_inativos:
            stmt = stmt.where(MedicamentoPaciente.ativo.is_(True))
        return list(db.session.scalars(stmt))

    def get_of_paciente(self, paciente_id: int, medicamento_id: int) -> MedicamentoPaciente | None:
        return db.session.scalar(
            select(MedicamentoPaciente).where(
                MedicamentoPaciente.id == medicamento_id, MedicamentoPaciente.paciente_id == paciente_id
            )
        )


class CondicaoMedicaRepository(BaseRepository[CondicaoMedica]):
    """Catálogo de condições médicas."""

    model = CondicaoMedica

    def list_all(self) -> list[CondicaoMedica]:
        return list(db.session.scalars(select(CondicaoMedica).order_by(CondicaoMedica.nome)))

    def get_by_nome(self, nome: str) -> CondicaoMedica | None:
        return db.session.scalar(select(CondicaoMedica).where(CondicaoMedica.nome == nome))


class PacienteCondicaoRepository(BaseRepository[PacienteCondicaoMedica]):
    model = PacienteCondicaoMedica

    def list_by_paciente(self, paciente_id: int, *, incluir_inativas: bool = False) -> list[PacienteCondicaoMedica]:
        stmt = (
            select(PacienteCondicaoMedica)
            .where(PacienteCondicaoMedica.paciente_id == paciente_id)
            .options(selectinload(PacienteCondicaoMedica.condicao))
            .order_by(PacienteCondicaoMedica.id)
        )
        if not incluir_inativas:
            stmt = stmt.where(PacienteCondicaoMedica.ativo.is_(True))
        return list(db.session.scalars(stmt))

    def get_of_paciente(self, paciente_id: int, vinculo_id: int) -> PacienteCondicaoMedica | None:
        return db.session.scalar(
            select(PacienteCondicaoMedica).where(
                PacienteCondicaoMedica.id == vinculo_id, PacienteCondicaoMedica.paciente_id == paciente_id
            )
        )

    def get_active_link(self, paciente_id: int, condicao_id: int) -> PacienteCondicaoMedica | None:
        return db.session.scalar(
            select(PacienteCondicaoMedica).where(
                PacienteCondicaoMedica.paciente_id == paciente_id,
                PacienteCondicaoMedica.condicao_id == condicao_id,
                PacienteCondicaoMedica.ativo.is_(True),
            )
        )
