from io import BytesIO

from flask import Blueprint, jsonify, request, send_file

from app.api.helpers import responds, validate
from app.schemas.clinico import (
    AlergiaCreate,
    AlergiaOut,
    AlergiaUpdate,
    CondicaoPacienteCreate,
    CondicaoPacienteOut,
    CondicaoPacienteUpdate,
    IncluirInativosQuery,
    MedicamentoCreate,
    MedicamentoOut,
    MedicamentoUpdate,
)
from app.schemas.paciente import (
    FotoOut,
    PacienteCreate,
    PacienteCreateOut,
    PacienteListQuery,
    PacienteOut,
    PacienteUpdate,
    ProntuarioOut,
)
from app.security import permissions
from app.security.auth import auth_required, current_user
from app.services.clinico import AlergiaService, CondicaoPacienteService, MedicamentoService
from app.services.pacientes import PacienteService

bp = Blueprint("pacientes", __name__, url_prefix="/pacientes")
pacientes = PacienteService()
alergias = AlergiaService()
medicamentos = MedicamentoService()
condicoes = CondicaoPacienteService()


# --- Pacientes (CRUD) ------------------------------------------------------------
@bp.get("")
@auth_required()
@validate(query=PacienteListQuery)
@responds(PacienteOut, many=True)
def listar(query: PacienteListQuery):
    """Busca pacientes (?busca=nome ou ?cpf=só-dígitos)."""
    return pacientes.search(query)


@bp.post("")
@auth_required(*permissions.PATIENT_REGISTRY)
@validate(body=PacienteCreate)
@responds(PacienteCreateOut, status=201)
def cadastrar(body: PacienteCreate):
    """Cadastra o paciente e cria automaticamente o prontuário 1:1."""
    return pacientes.create(body)


@bp.get("/<int:paciente_id>")
@auth_required()
@responds(PacienteOut)
def obter(paciente_id: int):
    """Dados cadastrais do paciente."""
    return pacientes.get(paciente_id)


@bp.put("/<int:paciente_id>")
@auth_required(*permissions.PATIENT_REGISTRY)
@validate(body=PacienteUpdate)
@responds(PacienteOut)
def atualizar(paciente_id: int, body: PacienteUpdate):
    """Atualiza o cadastro (campos omitidos são preservados)."""
    return pacientes.update(paciente_id, body)


@bp.get("/<int:paciente_id>/foto")
@auth_required()
def foto(paciente_id: int):
    """Foto de perfil (imagem). 404 se o paciente ainda não tem foto."""
    f = pacientes.get_foto(paciente_id)
    resposta = send_file(BytesIO(f.conteudo), mimetype=f.mime_type, as_attachment=False,
                         download_name=f"paciente-{paciente_id}")
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["Cache-Control"] = "private, no-store"
    return resposta


@bp.put("/<int:paciente_id>/foto")
@auth_required(*permissions.PATIENT_REGISTRY)
def enviar_foto(paciente_id: int):
    """Define ou troca a foto de perfil (multipart, campo `arquivo`; JPG ou PNG de até 2 MB)."""
    f = pacientes.set_foto(current_user(), paciente_id, request.files.get("arquivo"))
    return jsonify(FotoOut.model_validate(f, from_attributes=True).model_dump(mode="json"))


@bp.delete("/<int:paciente_id>/foto")
@auth_required(*permissions.PATIENT_REGISTRY)
@responds(status=204)
def remover_foto(paciente_id: int):
    """Remove a foto de perfil."""
    pacientes.remove_foto(paciente_id)


@bp.delete("/<int:paciente_id>")
@auth_required(*permissions.PATIENT_DELETE)
@responds(status=204)
def excluir(paciente_id: int):
    """Exclui paciente sem atendimentos (com atendimentos: 409)."""
    pacientes.delete(paciente_id)


@bp.get("/<int:paciente_id>/prontuario")
@auth_required(*permissions.CLINICAL)
@responds(ProntuarioOut)
def prontuario(paciente_id: int):
    """Visão clínica agregada do paciente (a recepção não acessa)."""
    return pacientes.get_prontuario(current_user(), paciente_id)


# --- Alergias ------------------------------------------------------------------------
@bp.get("/<int:paciente_id>/alergias")
@auth_required(*permissions.CLINICAL)
@validate(query=IncluirInativosQuery)
@responds(AlergiaOut, many=True)
def listar_alergias(paciente_id: int, query: IncluirInativosQuery):
    """Lista alergias ativas (?incluir_inativos=true para o histórico)."""
    return alergias.list(paciente_id, incluir_inativos=query.incluir_inativos)


@bp.post("/<int:paciente_id>/alergias")
@auth_required(*permissions.ALUNO)
@validate(body=AlergiaCreate)
@responds(AlergiaOut, status=201)
def adicionar_alergia(paciente_id: int, body: AlergiaCreate):
    """Registra uma alergia. ALUNO."""
    return alergias.create(paciente_id, body)


@bp.get("/<int:paciente_id>/alergias/<int:alergia_id>")
@auth_required(*permissions.CLINICAL)
@responds(AlergiaOut)
def obter_alergia(paciente_id: int, alergia_id: int):
    """Consulta uma alergia."""
    return alergias.get(paciente_id, alergia_id)


@bp.put("/<int:paciente_id>/alergias/<int:alergia_id>")
@auth_required(*permissions.ALUNO)
@validate(body=AlergiaUpdate)
@responds(AlergiaOut)
def atualizar_alergia(paciente_id: int, alergia_id: int, body: AlergiaUpdate):
    """Atualiza uma alergia. ALUNO."""
    return alergias.update(paciente_id, alergia_id, body)


@bp.delete("/<int:paciente_id>/alergias/<int:alergia_id>")
@auth_required(*permissions.ALUNO)
@responds(status=204)
def inativar_alergia(paciente_id: int, alergia_id: int):
    """Inativa a alergia (o histórico é preservado). ALUNO."""
    alergias.deactivate(paciente_id, alergia_id)


# --- Medicamentos ----------------------------------------------------------------------
@bp.get("/<int:paciente_id>/medicamentos")
@auth_required(*permissions.CLINICAL)
@validate(query=IncluirInativosQuery)
@responds(MedicamentoOut, many=True)
def listar_medicamentos(paciente_id: int, query: IncluirInativosQuery):
    """Lista medicamentos em uso (?incluir_inativos=true para o histórico)."""
    return medicamentos.list(paciente_id, incluir_inativos=query.incluir_inativos)


@bp.post("/<int:paciente_id>/medicamentos")
@auth_required(*permissions.ALUNO)
@validate(body=MedicamentoCreate)
@responds(MedicamentoOut, status=201)
def adicionar_medicamento(paciente_id: int, body: MedicamentoCreate):
    """Registra um medicamento. ALUNO."""
    return medicamentos.create(paciente_id, body)


@bp.get("/<int:paciente_id>/medicamentos/<int:medicamento_id>")
@auth_required(*permissions.CLINICAL)
@responds(MedicamentoOut)
def obter_medicamento(paciente_id: int, medicamento_id: int):
    """Consulta um medicamento."""
    return medicamentos.get(paciente_id, medicamento_id)


@bp.put("/<int:paciente_id>/medicamentos/<int:medicamento_id>")
@auth_required(*permissions.ALUNO)
@validate(body=MedicamentoUpdate)
@responds(MedicamentoOut)
def atualizar_medicamento(paciente_id: int, medicamento_id: int, body: MedicamentoUpdate):
    """Atualiza um medicamento. ALUNO."""
    return medicamentos.update(paciente_id, medicamento_id, body)


@bp.delete("/<int:paciente_id>/medicamentos/<int:medicamento_id>")
@auth_required(*permissions.ALUNO)
@responds(status=204)
def inativar_medicamento(paciente_id: int, medicamento_id: int):
    """Inativa o medicamento (o histórico é preservado). ALUNO."""
    medicamentos.deactivate(paciente_id, medicamento_id)


# --- Condições médicas ---------------------------------------------------------------------
@bp.get("/<int:paciente_id>/condicoes-medicas")
@auth_required(*permissions.CLINICAL)
@validate(query=IncluirInativosQuery)
@responds(CondicaoPacienteOut, many=True)
def listar_condicoes(paciente_id: int, query: IncluirInativosQuery):
    """Lista as condições médicas do paciente."""
    return condicoes.list(paciente_id, incluir_inativos=query.incluir_inativos)


@bp.post("/<int:paciente_id>/condicoes-medicas")
@auth_required(*permissions.ALUNO)
@validate(body=CondicaoPacienteCreate)
@responds(CondicaoPacienteOut, status=201)
def adicionar_condicao(paciente_id: int, body: CondicaoPacienteCreate):
    """Associa uma condição do catálogo ao paciente. ALUNO."""
    return condicoes.create(paciente_id, body)


@bp.get("/<int:paciente_id>/condicoes-medicas/<int:vinculo_id>")
@auth_required(*permissions.CLINICAL)
@responds(CondicaoPacienteOut)
def obter_condicao(paciente_id: int, vinculo_id: int):
    """Consulta uma condição médica do paciente."""
    return condicoes.get(paciente_id, vinculo_id)


@bp.put("/<int:paciente_id>/condicoes-medicas/<int:vinculo_id>")
@auth_required(*permissions.ALUNO)
@validate(body=CondicaoPacienteUpdate)
@responds(CondicaoPacienteOut)
def atualizar_condicao(paciente_id: int, vinculo_id: int, body: CondicaoPacienteUpdate):
    """Atualiza observação/ativo da condição. ALUNO."""
    return condicoes.update(paciente_id, vinculo_id, body)


@bp.delete("/<int:paciente_id>/condicoes-medicas/<int:vinculo_id>")
@auth_required(*permissions.ALUNO)
@responds(status=204)
def inativar_condicao(paciente_id: int, vinculo_id: int):
    """Inativa a condição (o histórico é preservado). ALUNO."""
    condicoes.deactivate(paciente_id, vinculo_id)
