from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.models.notification import Notification
from app.schemas.notification import NotificationOut

router = APIRouter()


@router.get("", response_model=list[NotificationOut])
def list_notifications(db: Session = Depends(get_db), user=Depends(current_user)):
    return list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == user.id, Notification.deleted_at.is_(None))
            .order_by(Notification.created_at.desc())
            .limit(50)
        )
    )


@router.post("/clear")
def clear_notifications(db: Session = Depends(get_db), user=Depends(current_user)):
    now = datetime.now(timezone.utc)
    db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.deleted_at.is_(None),
    ).update({"read_at": now, "deleted_at": now})
    db.commit()
    return {"status": "ok"}
