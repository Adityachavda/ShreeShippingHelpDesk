from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import decode_token
from app.models.user import User
from app.repositories.users import UserRepository

bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise AppError("Authentication required", 401, "not_authenticated")
    try:
        payload = decode_token(credentials.credentials)
    except ValueError as exc:
        raise AppError("Invalid access token", 401, "invalid_token") from exc
    user = UserRepository(db).get_by_id(int(payload["sub"]))
    if not user:
        raise AppError("Authentication required", 401, "not_authenticated")
    if not user.is_active:
        raise AppError("User account disabled", 403, "user_disabled")
    return user


def require_roles(*allowed: str):
    def checker(user: User = Depends(current_user)) -> User:
        role_names = {role.name for role in user.roles}
        role_names.add(user.role)
        if not role_names.intersection(allowed):
            raise AppError("Insufficient permissions", 403, "forbidden")
        return user

    return checker


def request_context(
    x_request_id: str | None = Header(default=None, alias="X-Request-ID"),
) -> dict:
    return {"request_id": x_request_id}
