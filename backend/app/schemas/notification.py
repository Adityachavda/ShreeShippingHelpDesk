from datetime import datetime

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    event_type: str
    entity_type: str | None
    entity_id: int | None
    read_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True
