"""Models SQLAlchemy. Importar este pacote registra todas as tabelas no metadata."""
from app.models.atendimento import Atendimento, Especialidade, SinaisVitais
from app.models.documento import DocumentoProntuario
from app.models.enums import (
    DecisaoAprovacao, FaceDente, PerfilUsuario, StatusFicha, TipoAlergia, TipoDocumento,
)
from app.models.ficha import Aprovacao, Ficha, FichaSemiologia, HistoricoStatusFicha
from app.models.odontograma import CondicaoOdontologica, Odontograma, OdontogramaRegistro
from app.models.paciente import (
    Alergia,
    CondicaoMedica,
    MedicamentoPaciente,
    PacienteCondicaoMedica,
    Paciente,
    Prontuario,
)
from app.models.usuario import ConviteAtivacao, RecuperacaoSenha, TokenRevogado, Usuario

__all__ = [
    "Alergia", "Aprovacao", "Atendimento", "CondicaoMedica", "CondicaoOdontologica", "ConviteAtivacao",
    "DecisaoAprovacao", "DocumentoProntuario", "Especialidade", "FaceDente", "Ficha", "FichaSemiologia",
    "HistoricoStatusFicha", "MedicamentoPaciente", "Odontograma", "OdontogramaRegistro",
    "Paciente", "PacienteCondicaoMedica", "PerfilUsuario", "Prontuario",
    "RecuperacaoSenha", "SinaisVitais", "StatusFicha", "TipoAlergia", "TipoDocumento", "TokenRevogado", "Usuario",
]
