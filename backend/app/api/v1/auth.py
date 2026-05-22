from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair, UserProfile
from app.services.auth import AuthService

router = APIRouter()


@router.post("/login", response_model=TokenPair)
@limiter.limit("8/minute")
async def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    return await AuthService(db).login(
        payload.username,
        payload.password,
        payload.remember_me,
        request.client.host if request.client else None,
        request.headers.get("user-agent"),
    )


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    return AuthService(db).refresh(payload.refresh_token)


@router.get("/me", response_model=UserProfile)
def me(user=Depends(current_user)):
    role_names = [role.name for role in user.roles] or [user.role]
    return UserProfile(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        display_name=user.full_name or user.username,
        email=user.email,
        phone=user.phone,
        department=user.department,
        branch=user.branch,
        role=user.role,
        roles=role_names,
    )


@router.post("/logout")
def logout():
    return {"status": "ok"}
