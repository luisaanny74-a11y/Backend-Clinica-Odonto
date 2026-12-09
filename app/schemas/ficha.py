from __future__ import annotations

from datetime import date, datetime

from pydantic import Field, model_validator

from app.models.enums import DecisaoAprovacao, PerfilUsuario, StatusFicha
from app.schemas.common import InputSchema, OptStr, OutputSchema


class SemiologiaUpdate(InputSchema):
    """PATCH /fichas/{id}: somente os campos enviados são alterados."""

    queixa_principal: OptStr = None
    historia_doenca_atual: OptStr = None
    antecedentes_familiares: OptStr = None
    medicamentos_alergias: OptStr = None
    habitos_historia_odontologica: OptStr = None
    observacoes_gerais: OptStr = None
    diagnostico: OptStr = None
    plano_tratamento: OptStr = None
    necessita_encaminhamento: bool | None = None
    especialidade_encaminhamento_id: int | None = Field(default=None, ge=1)
    motivo_encaminhamento: OptStr = None


class SemiologiaOut(OutputSchema):
    queixa_principal: str | None = None
    historia_doenca_atual: str | None = None
    antecedentes_familiares: str | None = None
    medicamentos_alergias: str | None = None
    habitos_historia_odontologica: str | None = None
    observacoes_gerais: str | None = None
    diagnostico: str | None = None
    plano_tratamento: str | None = None
    necessita_encaminhamento: bool | None = False
    especialidade_encaminhamento_id: int | None = None
    especialidade_encaminhamento_nome: str | None = None
    motivo_encaminhamento: str | None = None


class FichaPacienteOut(OutputSchema):
    id: int
    prontuario_id: int | None = None
    nome_completo: str
    cpf: str | None = None
    data_nascimento: date | None = None
    sexo: str | None = None


class FichaAlunoOut(OutputSchema):
    id: int
    nome: str
    matricula: str | None = None
    ativo: bool | None = None


class UltimaDecisaoOut(OutputSchema):
    """Quem aprovou ou pediu correção (só o nome do professor)."""

    professor_nome: str | None = None
    decisao: DecisaoAprovacao
    observacao: str | None = None
    criado_em: datetime


class ReaberturaOut(OutputSchema):
    """Ficha reaberta depois de aprovada (continua aqui mesmo após nova aprovação)."""

    aprovada_por: str | None = None
    aprovada_em: datetime
    reaberta_por: str | None = None
    reaberta_perfil: PerfilUsuario | None = None
    reaberta_em: datetime
    reenviada_por: str | None = None
    reenviada_em: datetime | None = None
    atual: bool


class ReabrirIn(InputSchema):
    motivo: str = Field(min_length=1, max_length=1000)


class FichaOut(OutputSchema):
    id: int
    atendimento_id: int
    tipo: str
    status: StatusFicha
    versao: int
    criada_em: datetime
    enviada_em: datetime | None = None
    aprovada_em: datetime | None = None
    semiologia: SemiologiaOut | None = None
    paciente: FichaPacienteOut
    aluno: FichaAlunoOut
    ultima_decisao: UltimaDecisaoOut | None = None
    reabertura: ReaberturaOut | None = None


class FichaCreateOut(OutputSchema):
    id: int
    atendimento_id: int
    status: StatusFicha
    versao: int


class FichaSubmitOut(OutputSchema):
    id: int
    status: StatusFicha


class FichasQuery(InputSchema):
    status: StatusFicha | None = None


class AprovacaoCreate(InputSchema):
    decisao: DecisaoAprovacao
    observacao: OptStr = None

    @model_validator(mode="after")
    def _correction_needs_reason(self):
        if self.decisao == DecisaoAprovacao.CORRECAO_SOLICITADA and not self.observacao:
            raise ValueError("Informe uma observação ao solicitar correção.")
        return self


class AprovacaoOut(OutputSchema):
    id: int
    ficha_id: int
    professor_id: int
    professor_nome: str | None = None
    professor_perfil: PerfilUsuario | None = None
    reabertura: bool = False
    decisao: DecisaoAprovacao
    observacao: str | None = None
    criado_em: datetime


class DecisaoOut(OutputSchema):
    message: str
    novo_status: StatusFicha


class HistoricoStatusOut(OutputSchema):
    id: int
    status_anterior: str | None = None
    status_novo: str
    usuario_id: int
    usuario_nome: str | None = None
    usuario_perfil: PerfilUsuario | None = None
    evento: str
    criado_em: datetime
