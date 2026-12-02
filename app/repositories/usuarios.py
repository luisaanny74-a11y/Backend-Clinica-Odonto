from __future__ import annotations

from sqlalchemy import func, select

from app.extensions import db
from app.models import ConviteAtivacao, PerfilUsuario, RecuperacaoSenha, TokenRevogado, Usuario
from app.repositories.base import BaseRepository
from app.utils.time import utcnow


class UsuarioRepository(BaseRepository[Usuario]):
    model = Usuario

    def get_active(self, id_: int) -> Usuario | None:
        return db.session.scalar(select(Usuario).where(Usuario.id == id_, Usuario.ativo.is_(True)))

    def get_by_email(self, email: str) -> Usuario | None:
        return db.session.scalar(select(Usuario).where(Usuario.email == email))

    def get_by_matricula(self, matricula: str) -> Usuario | None:
        return db.session.scalar(select(Usuario).where(Usuario.matricula == matricula))

    def list(self, *, perfil: PerfilUsuario | None = None, ativo: bool | None = None,
             busca: str | None = None) -> list[Usuario]:
        stmt = select(Usuario).order_by(Usuario.nome, Usuario.id)
        if perfil is not None:
            stmt = stmt.where(Usuario.perfil == perfil)
        if ativo is not None:
            stmt = stmt.where(Usuario.ativo.is_(ativo))
        if busca:
            like = f"%{busca}%"
            stmt = stmt.where(Usuario.nome.ilike(like) | Usuario.email.ilike(like))
        return list(db.session.scalars(stmt))

    def count_active_admins(self) -> int:
        return db.session.scalar(
            select(func.count(Usuario.id)).where(
                Usuario.perfil == PerfilUsuario.ADMIN, Usuario.ativo.is_(True)
            )
        )


class TokenRevogadoRepository(BaseRepository[TokenRevogado]):
    model = TokenRevogado

    def is_revoked(self, jti: str) -> bool:
        return db.session.scalar(select(TokenRevogado.id).where(TokenRevogado.jti == jti)) is not None

    def purge_expired(self) -> int:
        result = db.session.execute(
            db.delete(TokenRevogado).where(TokenRevogado.expira_em < utcnow())
        )
        return result.rowcount or 0


class RecuperacaoSenhaRepository(BaseRepository[RecuperacaoSenha]):
    model = RecuperacaoSenha

    def get_pending(self, usuario_id: int) -> RecuperacaoSenha | None:
        """Código mais recente ainda não usado do usuário."""
        return db.session.scalar(
            select(RecuperacaoSenha)
            .where(RecuperacaoSenha.usuario_id == usuario_id, RecuperacaoSenha.usado_em.is_(None))
            .order_by(RecuperacaoSenha.id.desc())
            .limit(1)
        )

    def invalidate_all(self, usuario_id: int) -> None:
        db.session.execute(
            db.update(RecuperacaoSenha)
            .where(RecuperacaoSenha.usuario_id == usuario_id, RecuperacaoSenha.usado_em.is_(None))
            .values(usado_em=utcnow())
        )


class ConviteAtivacaoRepository(BaseRepository[ConviteAtivacao]):
    model = ConviteAtivacao

    def get_by_token_hash(self, token_hash: str) -> ConviteAtivacao | None:
        return db.session.scalar(select(ConviteAtivacao).where(ConviteAtivacao.token_hash == token_hash))

    def invalidate_all(self, usuario_id: int) -> None:
        db.session.execute(
            db.update(ConviteAtivacao)
            .where(ConviteAtivacao.usuario_id == usuario_id, ConviteAtivacao.usado_em.is_(None))
            .values(usado_em=utcnow())
        )
