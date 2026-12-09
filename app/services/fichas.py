from __future__ import annotations

from sqlalchemy import delete

from app import database
from app.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.extensions import db
from app.models import (
    Aprovacao,
    Ficha,
    FichaSemiologia,
    OdontogramaRegistro,
    PerfilUsuario,
    StatusFicha,
    Usuario,
)
from app.models.enums import DecisaoAprovacao
from app.repositories.atendimentos import EspecialidadeRepository
from app.repositories.fichas import FichaRepository
from app.schemas.ficha import AprovacaoCreate, FichasQuery, ReabrirIn, SemiologiaUpdate
from app.services import access, ficha_workflow as workflow
from app.services._utils import apply_changes, field_error
from app.utils.time import utcnow

TIPO_SEMIOLOGIA = "SEMIOLOGIA"


class FichaService:
    def __init__(self, fichas=None, especialidades=None):
        self.fichas = fichas or FichaRepository()
        self.especialidades = especialidades or EspecialidadeRepository()

    # --- helpers --------------------------------------------------------------------
    def _get(self, ficha_id: int) -> Ficha:
        ficha = self.fichas.get(ficha_id)
        if ficha is None:
            raise NotFoundError("Ficha não encontrada.")
        return ficha

    def _lock(self, ficha_id: int) -> Ficha:
        """Para mudar a ficha: quem chegar depois espera e vê o resultado da primeira ação."""
        ficha = self.fichas.get_for_update(ficha_id)
        if ficha is None:
            raise NotFoundError("Ficha não encontrada.")
        return ficha

    @staticmethod
    def _ensure_responsible_student(user: Usuario, ficha: Ficha, message: str) -> None:
        if ficha.atendimento.aluno_id != user.id:
            raise ForbiddenError(message)

    @staticmethod
    def _ensure_can_view(user: Usuario, ficha: Ficha) -> None:
        if not access.ficha_visible(user, ficha):
            raise NotFoundError("Ficha não encontrada.")
        if access.is_reviewer(user) or user.perfil == PerfilUsuario.ADMIN:
            return
        if user.perfil == PerfilUsuario.ALUNO and (
            ficha.atendimento.aluno_id == user.id or ficha.status == StatusFicha.APROVADA
        ):
            return
        raise ForbiddenError("Você não tem permissão para acessar esta ficha.")

    @staticmethod
    def _ensure_can_view_review(user: Usuario, ficha: Ficha) -> None:
        if user.perfil == PerfilUsuario.ALUNO and ficha.atendimento.aluno_id != user.id:
            raise ForbiddenError("Apenas o aluno responsável pode consultar as decisões desta ficha.")

    # --- criação / consulta ------------------------------------------------------------
    def create_semiologia(self, aluno: Usuario, atendimento_id: int) -> Ficha:
        atendimento = access.get_atendimento_owned(aluno, atendimento_id, message="Não autorizado a alterar este atendimento.")
        self.fichas.lock_prontuario(atendimento.prontuario_id)
        existente = self.fichas.rascunho_do_aluno(
            aluno_id=aluno.id, prontuario_id=atendimento.prontuario_id, tipo=TIPO_SEMIOLOGIA
        )
        if existente is not None:
            raise ConflictError(
                "Você já tem um rascunho de Semiologia deste paciente. Continue o rascunho em Atendimentos.",
                extra={
                    "codigo": "RASCUNHO_EXISTENTE",
                    "atendimento_id": existente.atendimento_id,
                    "ficha_id": existente.id,
                },
            )
        ficha = Ficha(
            atendimento_id=atendimento.id, tipo=TIPO_SEMIOLOGIA, status=StatusFicha.RASCUNHO, versao=1
        )
        ficha.semiologia = FichaSemiologia()
        self.fichas.add(ficha)
        database.flush()
        self.fichas.add_history(ficha, anterior=None, novo=StatusFicha.RASCUNHO, usuario_id=aluno.id)
        database.commit()
        return ficha

    def get(self, user: Usuario, ficha_id: int) -> Ficha:
        ficha = self._get(ficha_id)
        self._ensure_can_view(user, ficha)
        return ficha

    def get_detail(self, user: Usuario, ficha_id: int):
        ficha = self.get(user, ficha_id)
        if user.perfil == PerfilUsuario.ALUNO and ficha.atendimento.aluno_id != user.id:
            return access.FichaDeOutroAluno(ficha)
        return ficha

    def list(self, user: Usuario, query: FichasQuery) -> list[Ficha]:
        fichas = self.fichas.list(status=query.status)
        return [ficha for ficha in fichas if access.ficha_visible(user, ficha)]

    def list_aprovacoes(self, user: Usuario, ficha_id: int) -> list[Aprovacao]:
        ficha = self.get(user, ficha_id)
        self._ensure_can_view_review(user, ficha)
        return self.fichas.list_aprovacoes(ficha.id)

    def list_historico(self, user: Usuario, ficha_id: int):
        ficha = self.get(user, ficha_id)
        self._ensure_can_view_review(user, ficha)
        return self.fichas.list_historico(ficha.id)

    # --- edição pelo aluno ------------------------------------------------------------------
    def save_draft(self, aluno: Usuario, ficha_id: int, data: SemiologiaUpdate) -> Ficha:
        ficha = self._lock(ficha_id)
        self._ensure_responsible_student(aluno, ficha, "Apenas o aluno responsável pode editar a ficha.")
        if not workflow.is_editable(ficha.status):
            raise BadRequestError("Ficha bloqueada para edição no status atual.")

        changes = data.model_dump(exclude_unset=True)
        destino = changes.get("especialidade_encaminhamento_id")
        if destino is not None and self.especialidades.get(destino) is None:
            raise field_error("especialidade_encaminhamento_id", "Especialidade de encaminhamento não encontrada.")

        if ficha.semiologia is None:
            ficha.semiologia = FichaSemiologia()
        apply_changes(ficha.semiologia, changes)
        database.commit()
        return ficha

    def submit(self, aluno: Usuario, ficha_id: int) -> Ficha:
        ficha = self._lock(ficha_id)
        self._ensure_responsible_student(aluno, ficha, "Operação negada.")
        destino = StatusFicha.AGUARDANDO_APROVACAO
        if not workflow.can_transition(ficha.status, destino):
            raise BadRequestError("Apenas rascunhos ou fichas em correção podem ser submetidos.")

        anterior = ficha.status
        if anterior == StatusFicha.CORRECAO_SOLICITADA:
            ficha.versao += 1  # reenvio após correção = nova versão do conteúdo
        ficha.status = destino
        ficha.enviada_em = utcnow()
        self.fichas.add_history(ficha, anterior=anterior, novo=destino, usuario_id=aluno.id)
        database.commit()
        return ficha

    def cancel_submission(self, aluno: Usuario, ficha_id: int) -> Ficha:
        """Desfaz o envio enquanto nenhum professor decidiu: a ficha volta para onde estava."""
        ficha = self._lock(ficha_id)
        self._ensure_responsible_student(aluno, ficha, "Apenas o aluno responsável pode cancelar o envio.")
        if ficha.status in (StatusFicha.APROVADA, StatusFicha.CORRECAO_SOLICITADA):
            raise ConflictError("Um professor já decidiu sobre este envio. Atualize a tela.")
        if ficha.status != StatusFicha.AGUARDANDO_APROVACAO:
            raise ConflictError("Esta ficha não está aguardando aprovação.")

        # quem já foi avaliada nunca volta a rascunho (e por isso nunca pode ser excluída)
        destino = StatusFicha.CORRECAO_SOLICITADA if ficha.aprovacoes else StatusFicha.RASCUNHO
        if destino == StatusFicha.RASCUNHO:
            self.fichas.lock_prontuario(ficha.atendimento.prontuario_id)
            outro = self.fichas.rascunho_do_aluno(
                aluno_id=aluno.id, prontuario_id=ficha.atendimento.prontuario_id,
                tipo=ficha.tipo, ignorar_ficha_id=ficha.id,
            )
            if outro is not None:
                raise ConflictError(
                    "Você já tem outro rascunho de Semiologia deste paciente. "
                    "Envie ou exclua esse rascunho antes de cancelar o envio."
                )
        if destino == StatusFicha.CORRECAO_SOLICITADA:
            envios = self.fichas.envios_for_update(ficha.id)
            ficha.versao = max(1, ficha.versao - 1)  # desfaz o aumento feito no reenvio
            ficha.enviada_em = self._envio_avaliado(ficha, envios)
        else:
            ficha.enviada_em = None
        ficha.status = destino
        self.fichas.add_history(
            ficha, anterior=StatusFicha.AGUARDANDO_APROVACAO, novo=destino, usuario_id=aluno.id
        )
        database.commit()
        return ficha

    @staticmethod
    def _envio_avaliado(ficha: Ficha, envios: list):
        """Data do último envio que um professor chegou a avaliar (não conta os cancelados)."""
        ultima = ficha.aprovacoes[-1].criado_em
        anteriores = [e.criado_em for e in envios[:-1] if e.criado_em <= ultima]
        return anteriores[-1] if anteriores else None

    def delete(self, aluno: Usuario, ficha_id: int) -> None:
        ficha = self._lock(ficha_id)
        self._ensure_responsible_student(
            aluno, ficha, "Apenas o aluno responsável pode excluir a ficha."
        )
        if ficha.status != StatusFicha.RASCUNHO:
            raise BadRequestError("Somente fichas em rascunho podem ser excluídas.")
        if ficha.aprovacoes:
            raise ConflictError("Esta ficha já foi avaliada e não pode ser excluída.")

        atendimento = ficha.atendimento
        is_only_ficha = all(item.id == ficha.id for item in atendimento.fichas)
        if is_only_ficha:
            db.session.execute(
                delete(OdontogramaRegistro).where(
                    OdontogramaRegistro.atendimento_id == atendimento.id
                )
            )
        self.fichas.delete(ficha)
        if is_only_ficha:
            database.flush()
            db.session.delete(atendimento)
        database.commit("A ficha possui registros vinculados e não pode ser excluída.")

    # --- revisão pelo professor -------------------------------------------------------------------
    def decide(self, professor: Usuario, ficha_id: int, data: AprovacaoCreate) -> StatusFicha:
        ficha = self._lock(ficha_id)
        self._ensure_can_view(professor, ficha)
        if ficha.status != StatusFicha.AGUARDANDO_APROVACAO:
            raise BadRequestError("Esta ficha não está aguardando revisão.")

        novo = (
            StatusFicha.APROVADA
            if data.decisao == DecisaoAprovacao.APROVADA
            else StatusFicha.CORRECAO_SOLICITADA
        )
        if not workflow.can_transition(ficha.status, novo):  # defesa extra: tabela é a fonte da verdade
            raise BadRequestError("Transição de status não permitida.")

        anterior = ficha.status
        ficha.status = novo
        if novo == StatusFicha.APROVADA:
            ficha.aprovada_em = utcnow()
        self.fichas.add_aprovacao(
            Aprovacao(ficha_id=ficha.id, professor_id=professor.id, decisao=data.decisao, observacao=data.observacao)
        )
        self.fichas.add_history(ficha, anterior=anterior, novo=novo, usuario_id=professor.id)
        database.commit()
        return novo

    def reopen(self, user: Usuario, ficha_id: int, data: ReabrirIn) -> Ficha:
        """Aprovada com erro: volta para correção. A aprovação continua registrada."""
        ficha = self._lock(ficha_id)
        self._ensure_can_view(user, ficha)
        if ficha.status != StatusFicha.APROVADA:
            raise ConflictError("Esta ficha não está aprovada. Ela pode já ter sido reaberta: atualize a tela.")

        novo = StatusFicha.CORRECAO_SOLICITADA
        ficha.status = novo
        ficha.aprovada_em = None
        self.fichas.add_aprovacao(
            Aprovacao(
                ficha_id=ficha.id,
                professor_id=user.id,
                decisao=DecisaoAprovacao.CORRECAO_SOLICITADA,
                observacao=data.motivo,
            )
        )
        self.fichas.add_history(ficha, anterior=StatusFicha.APROVADA, novo=novo, usuario_id=user.id)
        database.commit()
        return ficha
