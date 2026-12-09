"""Grupos de perfis reutilizados nas rotas (um único lugar para ajustar permissões)."""
from app.models.enums import PerfilUsuario as P

ALL = tuple(P)
ADMIN = (P.ADMIN,)
ALUNO = (P.ALUNO,)
PROFESSOR = (P.PROFESSOR,)
RT = (P.RESPONSAVEL_TECNICA,)
# Quem revisa fichas (aprova, pede correção, reabre): o professor e a Responsável Técnica
REVIEWERS = (P.PROFESSOR, P.RESPONSAVEL_TECNICA)
# Quem pode ler o prontuário/dados clínicos (a recepção NÃO acessa dados clínicos)
CLINICAL = (P.ALUNO, P.PROFESSOR, P.ADMIN, P.RESPONSAVEL_TECNICA)
# Quem pode cadastrar/editar o cadastro básico do paciente
PATIENT_REGISTRY = (P.ALUNO, P.ADMIN, P.RECEPCAO, P.RESPONSAVEL_TECNICA)
# Excluir cadastros é permitido à administração e à Responsável Técnica; o serviço
# bloqueia a remoção quando já existe histórico de atendimentos.
PATIENT_DELETE = (P.ADMIN, P.RESPONSAVEL_TECNICA)
