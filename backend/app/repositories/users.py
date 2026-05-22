from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import RoleName
from app.models.notification import AuditLog
from app.models.user import RefreshToken, Role, User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_username(self, username: str) -> User | None:
        return self.db.scalar(select(User).where(User.username == username, User.deleted_at.is_(None)))

    def get_by_username_any(self, username: str) -> User | None:
        return self.db.scalar(select(User).where(User.username == username))

    def list_users(self, search: str | None = None) -> list[User]:
        query = select(User).where(User.deleted_at.is_(None)).order_by(User.username)
        if search:
            like = f"%{search}%"
            query = query.where((User.username.like(like)) | (User.full_name.like(like)) | (User.email.like(like)))
        return list(self.db.scalars(query.limit(200)))

    def get_or_create_role(self, name: str) -> Role:
        role = self.db.scalar(select(Role).where(Role.name == name))
        if role:
            return role
        role = Role(name=name, description=f"{name} role")
        self.db.add(role)
        self.db.flush()
        return role

    def get_or_create_from_username(self, username: str) -> User:
        user = self.get_by_username(username)
        if not user:
            user = User(
                username=username,
                role=RoleName.EMPLOYEE.value,
                is_active=True,
                created_from_bc=True,
            )
            self.db.add(user)
            user.roles = [self.get_or_create_role(RoleName.EMPLOYEE.value)]
        elif not user.roles:
            user.roles = [self.get_or_create_role(user.role or RoleName.EMPLOYEE.value)]
        user.role = user.role or RoleName.EMPLOYEE.value
        user.last_login_at = datetime.now(timezone.utc)
        self.db.flush()
        return user

    def create_or_update_local_admin(self, username: str, password_hash: str) -> User:
        user = self.get_by_username_any(username)
        if not user:
            user = User(
                username=username,
                full_name="System Administrator",
                role=RoleName.IT_ADMIN.value,
                password_hash=password_hash,
                is_active=True,
                created_from_bc=False,
            )
            self.db.add(user)
        user.deleted_at = None
        user.role = RoleName.IT_ADMIN.value
        user.password_hash = password_hash
        user.is_active = True
        user.created_from_bc = False
        user.roles = [self.get_or_create_role(RoleName.IT_ADMIN.value)]
        self.db.flush()
        return user

    def create_user_admin(self, username: str, role: str, full_name: str | None = None, branch: str | None = None, password_hash: str | None = None) -> User:
        existing = self.get_by_username_any(username)
        if existing:
            existing.deleted_at = None
            existing.is_active = True
            existing.role = role
            existing.full_name = full_name or existing.full_name
            existing.branch = branch or existing.branch
            if password_hash and role != RoleName.EMPLOYEE.value:
                existing.password_hash = password_hash
            existing.roles = [self.get_or_create_role(role)]
            self.db.flush()
            return existing
        user = User(username=username, role=role, full_name=full_name, branch=branch, is_active=True, created_from_bc=False)
        if password_hash and role != RoleName.EMPLOYEE.value:
            user.password_hash = password_hash
        self.db.add(user)
        user.roles = [self.get_or_create_role(role)]
        self.db.flush()
        return user

    def add_refresh_token(self, user_id: int, token_hash: str, expires_at: datetime) -> RefreshToken:
        refresh = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self.db.add(refresh)
        self.db.flush()
        return refresh

    def active_refresh_tokens(self, user_id: int) -> list[RefreshToken]:
        now = datetime.now(timezone.utc)
        return list(
            self.db.scalars(
                select(RefreshToken).where(
                    RefreshToken.user_id == user_id,
                    RefreshToken.revoked_at.is_(None),
                    RefreshToken.expires_at > now,
                    RefreshToken.deleted_at.is_(None),
                )
            )
        )

    def add_login_audit(
        self,
        username: str,
        success: bool,
        reason: str,
        user_id: int | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLog:
        audit = AuditLog(
            actor_id=user_id,
            action="login_success" if success else "login_failed",
            entity_type="auth",
            entity_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"username={username}; reason={reason}",
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(audit)
        self.db.flush()
        return audit

    def update_user_admin(self, user: User, values: dict) -> User:
        role_name = values.pop("role", None)
        password_hash = values.pop("password_hash", None)
        for key, value in values.items():
            setattr(user, key, value)
        if role_name:
            normalized_role = role_name.value if hasattr(role_name, "value") else str(role_name)
            user.role = normalized_role
            user.roles = [self.get_or_create_role(normalized_role)]
        if password_hash and user.role != RoleName.EMPLOYEE.value:
            user.password_hash = password_hash
        self.db.flush()
        return user
