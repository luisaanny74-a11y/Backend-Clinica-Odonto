from __future__ import annotations

from app import database
from app.errors import BadRequestError, ConflictError, NotFoundError
from app.models import PerfilUsuario, Usuario
from app.repositories.usuarios import ConviteAtivacaoRepository, UsuarioRepository
from app.schemas.usuario import UsuarioCreate, UsuarioListQuery, UsuarioUpdate
from app.security.passwords import hash_password
from app.services._utils import apply_changes, ensure_not_null


class UsuarioService:
    def __init__(self, usuarios=None, convites=None):
        self.usuarios = usuarios or UsuarioRepository()
        self.convites = convites or ConviteAtivacaoRepository()

    def _get(self, usuario_id: int) -> Usuario:
        usuario = self.usuarios.get(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado.")
        return usuario

    def _ensure_not_last_admin(self, usuario: Usuario) -> None:
        if usuario.perfil == PerfilUsuario.ADMIN and usuario.ativo and self.usuarios.count_active_admins() <= 1:
            raise BadRequestError("Não é possível remover, inativar ou rebaixar o único administrador ativo.")

    def _ensure_unique(self, *, email: str | None, matricula: str | None, ignore_id: int | None = None) -> None:
        if email:
            other = self.usuarios.get_by_email(email)
            if other and other.id != ignore_id:
                raise ConflictError("E-mail já cadastrado.")
        if matricula:
            other = self.usuarios.get_by_matricula(matricula)
            if other and other.id != ignore_id:
                raise ConflictError("Matrícula já cadastrada.")

    # --- consultas --------------------------------------------------------------
    def list(self, query: UsuarioListQuery) -> list[Usuario]:
        return self.usuarios.list(perfil=query.perfil, ativo=query.ativo, busca=query.busca)

    def get(self, usuario_id: int) -> Usuario:
        return self._get(usuario_id)

    def list_active_students(self) -> list[Usuario]:
        return self.usuarios.list(perfil=PerfilUsuario.ALUNO, ativo=True)

    # --- escrita (ADMIN) ----------------------------------------------------------
    def create(self, data: UsuarioCreate) -> Usuario:
        self._ensure_unique(email=data.email, matricula=data.matricula)
        usuario = Usuario(
            nome=data.nome,
            email=data.email,
            senha_hash=hash_password(data.senha),
            matricula=data.matricula,
            perfil=data.perfil,
            ativo=True,
        )
        self.usuarios.add(usuario)
        database.commit("E-mail ou matrícula já cadastrados.")
        return usuario

    def update(self, actor: Usuario, usuario_id: int, data: UsuarioUpdate) -> Usuario:
        usuario = self._get(usuario_id)
        changes = data.model_dump(exclude_unset=True)
        ensure_not_null(changes, ("nome", "email", "perfil", "senha"))

        self._ensure_unique(email=changes.get("email"), matricula=changes.get("matricula"), ignore_id=usuario.id)

        novo_perfil = changes.get("perfil")
        if novo_perfil is not None and novo_perfil != usuario.perfil:
            if usuario.id == actor.id:
                raise BadRequestError("Você não pode alterar o seu próprio perfil.")
            self._ensure_not_last_admin(usuario)

        if "senha" in changes:
            changes["senha_hash"] = hash_password(changes.pop("senha"))
        apply_changes(usuario, changes)
        database.commit("E-mail ou matrícula já cadastrados.")
        return usuario

    def set_status(self, actor: Usuario, usuario_id: int, ativo: bool) -> Usuario:
        usuario = self._get(usuario_id)
        if not ativo:
            if usuario.id == actor.id:
                raise BadRequestError("Você não pode inativar a própria conta.")
            self._ensure_not_last_admin(usuario)
        usuario.ativo = ativo
        # A decisão da Coordenação prevalece: um convite pendente não pode reativar a conta depois.
        self.convites.invalidate_all(usuario.id)
        database.commit()
        return usuario

    def delete(self, actor: Usuario, usuario_id: int) -> None:
        usuario = self._get(usuario_id)
        if usuario.id == actor.id:
            raise BadRequestError("Você não pode excluir a própria conta.")
        self._ensure_not_last_admin(usuario)
        self.usuarios.delete(usuario)
        database.commit(
            "O usuário possui atendimentos ou registros vinculados e não pode ser excluído. Inative a conta em vez disso."
        )
