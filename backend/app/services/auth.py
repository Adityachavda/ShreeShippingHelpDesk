from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    verify_password,
    verify_token_hash,
)
from app.repositories.users import UserRepository
from app.schemas.auth import TokenPair
from app.services.business_central import BusinessCentralAuthClient
from app.models.notification import LoginAttempt


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.bc = BusinessCentralAuthClient()

    async def login(
        self,
        username: str,
        password: str,
        remember_me: bool,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenPair:
        self._ensure_not_locked(username, ip_address)
        local_user = self.users.get_by_username(username)
        if local_user and local_user.password_hash:
            if not verify_password(password, local_user.password_hash):
                self._record_failed_attempt(username, ip_address)
                self.users.add_login_audit(username, False, "local_invalid_password", local_user.id, ip_address, user_agent)
                self.db.commit()
                raise AppError("Invalid username or password", 401, "invalid_credentials")
            self._clear_failed_attempts(username, ip_address)
            return self._issue_tokens(local_user, remember_me, username, "local_password", ip_address, user_agent)

        try:
            await self.bc.validate_credentials(username, password)
        except AppError as exc:
            if exc.status_code == 401:
                self._record_failed_attempt(username, ip_address)
            self.users.add_login_audit(username, False, exc.code, ip_address=ip_address, user_agent=user_agent)
            self.db.commit()
            raise

        user = self.users.get_or_create_from_username(username)
        self._clear_failed_attempts(username, ip_address)
        return self._issue_tokens(user, remember_me, username, "bc_http_200", ip_address, user_agent)

    def _attempt_key(self, username: str, ip_address: str | None) -> LoginAttempt | None:
        return self.db.scalar(select(LoginAttempt).where(LoginAttempt.username == username, LoginAttempt.ip_address == ip_address))

    def _ensure_not_locked(self, username: str, ip_address: str | None) -> None:
        attempt = self._attempt_key(username, ip_address)
        now = datetime.now(timezone.utc)
        if attempt and attempt.blocked_until and attempt.blocked_until > now:
            raise AppError("Too many failed login attempts. Try again after 1 hour.", 429, "login_locked")

    def _record_failed_attempt(self, username: str, ip_address: str | None) -> None:
        now = datetime.now(timezone.utc)
        attempt = self._attempt_key(username, ip_address)
        if not attempt:
            attempt = LoginAttempt(username=username, ip_address=ip_address, created_at=now, updated_at=now)
            self.db.add(attempt)
        attempt.failed_count += 1
        attempt.last_failed_at = now
        attempt.updated_at = now
        if attempt.failed_count >= 10:
            attempt.blocked_until = now + timedelta(hours=1)
        self.db.flush()

    def _clear_failed_attempts(self, username: str, ip_address: str | None) -> None:
        attempt = self._attempt_key(username, ip_address)
        if attempt:
            attempt.failed_count = 0
            attempt.blocked_until = None
            attempt.updated_at = datetime.now(timezone.utc)
            self.db.flush()

    def _issue_tokens(
        self,
        user,
        remember_me: bool,
        username: str,
        audit_reason: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> TokenPair:
        if not user.is_active:
            self.users.add_login_audit(username, False, "disabled", user.id, ip_address, user_agent)
            self.db.commit()
            raise AppError("User account disabled", 403, "user_disabled")
        roles = [role.name for role in user.roles] or [user.role]
        access = create_access_token(user.id, roles)
        refresh = create_refresh_token(user.id)
        refresh_days = 30 if remember_me else settings.REFRESH_TOKEN_EXPIRE_DAYS
        self.users.add_refresh_token(
            user.id,
            hash_token(refresh),
            datetime.now(timezone.utc) + timedelta(days=refresh_days),
        )
        self.users.add_login_audit(username, True, audit_reason, user.id, ip_address, user_agent)
        self.db.commit()
        return TokenPair(access_token=access, refresh_token=refresh)

    def refresh(self, token: str) -> TokenPair:
        payload = decode_token(token, "refresh")
        user = self.users.get_by_id(int(payload["sub"]))
        if not user:
            raise AppError("User not found", 401, "invalid_refresh")
        if not user.is_active:
            raise AppError("User account disabled", 403, "user_disabled")
        if not any(verify_token_hash(token, row.token_hash) for row in self.users.active_refresh_tokens(user.id)):
            raise AppError("Refresh token revoked or expired", 401, "invalid_refresh")
        roles = [role.name for role in user.roles]
        refresh = create_refresh_token(user.id)
        self.users.add_refresh_token(
            user.id,
            hash_token(refresh),
            datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        self.db.commit()
        return TokenPair(access_token=create_access_token(user.id, roles), refresh_token=refresh)
