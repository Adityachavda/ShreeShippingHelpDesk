from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import MessageType, TicketPriority, TicketStatus


class TicketCreate(BaseModel):
    subject: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=3)
    category_id: int
    subcategory_id: int | None = None
    department_id: int | None = None
    priority: TicketPriority = TicketPriority.MEDIUM
    branch: str | None = Field(None, max_length=120)


class TicketUpdate(BaseModel):
    subject: str | None = Field(None, min_length=3, max_length=255)
    description: str | None = Field(None, min_length=3)
    category_id: int | None = None
    subcategory_id: int | None = None
    department_id: int | None = None
    priority: TicketPriority | None = None


class TicketAssign(BaseModel):
    assigned_engineer_id: int


class TicketStatusChange(BaseModel):
    status: TicketStatus
    note: str | None = Field(None, max_length=2000)


class TicketMessageCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=5000)
    message_type: MessageType = MessageType.REPLY


class AttachmentOut(BaseModel):
    id: int
    original_name: str
    file_path: str
    content_type: str
    file_size: int
    uploaded_by_id: int
    uploaded_by_name: str | None = None
    created_at: datetime
    download_url: str | None = None

    class Config:
        from_attributes = True


class TicketMessageOut(BaseModel):
    id: int
    body: str
    message_type: MessageType
    author_id: int
    author_name: str | None = None
    author_role: str | None = None
    created_at: datetime
    read_at: datetime | None
    attachments: list[AttachmentOut] = []

    class Config:
        from_attributes = True


class TicketOut(BaseModel):
    id: int
    ticket_number: str
    subject: str
    description: str
    priority: TicketPriority
    status: TicketStatus
    branch: str | None
    category_id: int
    subcategory_id: int | None
    department_id: int | None
    assigned_engineer_id: int | None
    created_by_id: int
    created_by_name: str | None = None
    assigned_engineer_name: str | None = None
    category_name: str | None = None
    created_at: datetime
    closed_at: datetime | None
    due_at: datetime | None
    first_response_at: datetime | None = None
    first_response_minutes: int | None = None
    resolution_minutes: int | None = None
    unread_count: int = 0

    class Config:
        from_attributes = True


class TicketDetail(TicketOut):
    messages: list[TicketMessageOut] = []
    attachments: list[AttachmentOut] = []


class TicketList(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int
