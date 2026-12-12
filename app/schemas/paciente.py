from __future__ import annotations

from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, Field, field_validator

from app.models.enums import StatusFicha, TipoAlergia
from app.schemas.clinico import AlergiaOut, CondicaoPacienteOut, MedicamentoOut
from app.schemas.common import InputSchema, OptStr, OutputSchema, empty_to_none
from app.schemas.ficha import ReaberturaOut, UltimaDecisaoOut
from app.utils.time import utcnow
from app.utils.validators import only_digits


def _normalize_cpf(value: str | None) -> str | None:
    if value is None:
        return None
    digits = only_digits(value)
    if len(digits) != 11:
        raise ValueError("CPF deve conter 11 dígitos.")
    return digits


def _normalize_cep(value: str | None) -> str | None:
    if value is None:
        return None
    digits = only_digits(value)
    if len(digits) != 8:
        raise ValueError("CEP deve conter 8 dígitos.")
    return digits


def _normalize_uf(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.upper()
    if len(value) != 2 or not value.isalpha():
        raise ValueError("UF deve ter 2 letras.")
    return value


Cpf = Annotated[str | None, BeforeValidator(empty_to_none), AfterValidator(_normalize_cpf)]
Cep = Annotated[str | None, BeforeValidator(empty_to_none), AfterValidator(_normalize_cep)]
Uf = Annotated[str | None, BeforeValidator(empty_to_none), AfterValidator(_normalize_uf)]


class PacienteCreate(InputSchema):
    nome_completo: str = Field(min_length=3, max_length=150)
    nome_social: OptStr = Field(default=None, max_length=150)
    pronomes: OptStr = Field(default=None, max_length=30)
    pronomes_outro: OptStr = Field(default=None, max_length=60)
    cpf: Cpf = None
    rg: OptStr = Field(default=None, max_length=30)
    data_nascimento: date | None = None
    sexo: OptStr = Field(default=None, max_length=30)
    estado_civil: OptStr = Field(default=None, max_length=30)
    etnia: OptStr = Field(default=None, max_length=50)
    naturalidade: OptStr = Field(default=None, max_length=100)
    endereco: OptStr = Field(default=None, max_length=255)
    cep: Cep = None
    uf: Uf = None
    telefone: OptStr = Field(default=None, max_length=20)
    celular: OptStr = Field(default=None, max_length=20)
    profissao: OptStr = Field(default=None, max_length=100)
    escolaridade: OptStr = Field(default=None, max_length=100)

    @field_validator("data_nascimento")
    @classmethod
    def _birth_not_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > utcnow().date():
            raise ValueError("A data de nascimento não pode estar no futuro.")
        return value


class PacienteUpdate(PacienteCreate):
    """PUT /pacientes/{id}: atualização parcial (campos omitidos são preservados)."""

    nome_completo: str | None = Field(default=None, min_length=3, max_length=150)


class FotoOut(OutputSchema):
    paciente_id: int
    mime_type: str
    tamanho: int
    atualizada_em: datetime


class PacienteListQuery(InputSchema):
    busca: str | None = None
    cpf: str | None = None


class PacienteCreateOut(OutputSchema):
    paciente_id: int
    prontuario_id: int
    nome_completo: str


class PacienteOut(OutputSchema):
    id: int
    prontuario_id: int | None = None
    nome_completo: str
    nome_social: str | None = None
    pronomes: str | None = None
    pronomes_outro: str | None = None
    nome_exibicao: str | None = None
    tem_foto: bool = False
    foto_atualizada_em: datetime | None = None
    cpf: str | None = None
    rg: str | None = None
    data_nascimento: date | None = None
    sexo: str | None = None
    estado_civil: str | None = None
    etnia: str | None = None
    naturalidade: str | None = None
    endereco: str | None = None
    cep: str | None = None
    uf: str | None = None
    telefone: str | None = None
    celular: str | None = None
    profissao: str | None = None
    escolaridade: str | None = None
    criado_em: datetime


class ProntuarioAtendimentoOut(OutputSchema):
    id: int
    especialidade_id: int
    especialidade_nome: str | None = None
    aluno_id: int
    aluno_nome: str | None = None
    aluno_ativo: bool | None = None
    iniciado_em: datetime
    finalizado_em: datetime | None = None
    ficha_id: int | None = None
    status: StatusFicha | None = None
    observacao_correcao: str | None = None
    ultima_decisao: UltimaDecisaoOut | None = None
    reabertura: ReaberturaOut | None = None


class RelatoClinicoOut(OutputSchema):
    """O que o aluno escreveu em "Medicamentos em uso e alergias" de uma ficha."""

    ficha_id: int
    status: StatusFicha
    aluno_nome: str | None = None
    data: datetime
    texto: str


class ProntuarioOut(OutputSchema):
    id: int
    paciente_id: int
    criado_em: datetime
    paciente: PacienteOut
    condicoes_medicas: list[CondicaoPacienteOut] = Field(default_factory=list)
    alergias: list[AlergiaOut] = Field(default_factory=list)
    medicamentos: list[MedicamentoOut] = Field(default_factory=list)
    atendimentos: list[ProntuarioAtendimentoOut] = Field(default_factory=list)
    # do mais novo para o mais antigo, só das fichas que o usuário pode ver
    relatos: list[RelatoClinicoOut] = Field(default_factory=list)
