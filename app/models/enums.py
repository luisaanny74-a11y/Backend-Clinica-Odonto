import enum


class PerfilUsuario(str, enum.Enum):
    ALUNO = "ALUNO"
    PROFESSOR = "PROFESSOR"
    ADMIN = "ADMIN"
    RECEPCAO = "RECEPCAO"
    RESPONSAVEL_TECNICA = "RESPONSAVEL_TECNICA"


class StatusFicha(str, enum.Enum):
    RASCUNHO = "RASCUNHO"
    AGUARDANDO_APROVACAO = "AGUARDANDO_APROVACAO"
    CORRECAO_SOLICITADA = "CORRECAO_SOLICITADA"
    APROVADA = "APROVADA"


class TipoDocumento(str, enum.Enum):
    EXAME = "EXAME"
    DOCUMENTO = "DOCUMENTO"
    TERMO_CONSENTIMENTO = "TERMO_CONSENTIMENTO"


class TipoAlergia(str, enum.Enum):
    MEDICAMENTO = "MEDICAMENTO"
    ANESTESICO = "ANESTESICO"
    ALIMENTO = "ALIMENTO"
    MATERIAL = "MATERIAL"
    OUTRA = "OUTRA"


class TipoRegistroOdontograma(str, enum.Enum):
    MARCA = "MARCA"
    REMOCAO = "REMOCAO"


class AcaoEventoOdontograma(str, enum.Enum):
    CRIADA = "CRIADA"
    EDITADA = "EDITADA"
    EXCLUIDA = "EXCLUIDA"


class FaceDente(str, enum.Enum):
    VESTIBULAR = "VESTIBULAR"
    LINGUAL = "LINGUAL"
    PALATINA = "PALATINA"
    MESIAL = "MESIAL"
    DISTAL = "DISTAL"
    OCLUSAL = "OCLUSAL"
    INCISAL = "INCISAL"
    DENTE_INTEIRO = "DENTE_INTEIRO"


class DecisaoAprovacao(str, enum.Enum):
    APROVADA = "APROVADA"
    CORRECAO_SOLICITADA = "CORRECAO_SOLICITADA"
