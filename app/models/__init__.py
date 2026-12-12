"""Models SQLAlchemy. Importar este pacote registra todas as tabelas no metadata."""
from app.models.atendimento import Atendimento, Especialidade, SinaisVitais
from app.models.documento import DocumentoProntuario
from app.models.enums import (
    AcaoEventoOdontograma, DecisaoAprovacao, FaceDente, PerfilUsuario, StatusFicha, TipoAlergia, TipoDocumento,
    TipoRegistroOdontograma,
)
from app.models.ficha import Aprovacao, Ficha, FichaSemiologia, HistoricoStatusFicha
from app.models.odontograma import CondicaoOdontologica, Odontograma, OdontogramaEvento, OdontogramaRegistro
from app.models.paciente import (
    Alergia,
    CondicaoMedica,
    MedicamentoPaciente,
    PacienteCondicaoMedica,
    Paciente,
    PacienteFoto,
    Prontuario,
)
from app.models.usuario import ConviteAtivacao, RecuperacaoSenha, TokenRevogado, Usuario

__all__ = [
    "AcaoEventoOdontograma", "Alergia", "Aprovacao", "Atendimento", "CondicaoMedica", "CondicaoOdontologica", "ConviteAtivacao",
    "DecisaoAprovacao", "DocumentoProntuario", "Especialidade", "FaceDente", "Ficha", "FichaSemiologia",
    "HistoricoStatusFicha", "MedicamentoPaciente", "Odontograma", "OdontogramaEvento", "OdontogramaRegistro",
    "Paciente", "PacienteCondicaoMedica", "PacienteFoto", "PerfilUsuario", "Prontuario",
    "RecuperacaoSenha", "SinaisVitais", "StatusFicha", "TipoAlergia", "TipoDocumento", "TipoRegistroOdontograma", "TokenRevogado", "Usuario",
]
