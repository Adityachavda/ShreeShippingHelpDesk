from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_roles
from app.core.database import get_db
from app.schemas.ticket import (
    AttachmentOut,
    TicketAssign,
    TicketCreate,
    TicketDetail,
    TicketList,
    TicketMessageCreate,
    TicketMessageOut,
    TicketOut,
    TicketStatusChange,
    TicketUpdate,
)
from app.services.tickets import TicketService
from app.models.enums import TicketStatus
from app.core.exceptions import AppError
from app.models.ticket import TicketMessage
from datetime import datetime, timezone

router = APIRouter()


def can_view_ticket(user, ticket) -> bool:
    if user.role in {"IT Admin", "Management"}:
        return True
    if user.role == "IT Team":
        return ticket.assigned_engineer_id == user.id or ticket.created_by_id == user.id
    return ticket.created_by_id == user.id


@router.get("", response_model=TicketList)
def list_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    search: str | None = None,
    priority: str | None = None,
    assigned_to: int | None = None,
    created_by: int | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    if user.role == "Employee":
        created_by = user.id
    elif user.role == "IT Team":
        assigned_to = user.id
    items, total = TicketService(db).list_tickets(page, page_size, status, search, priority, assigned_to, created_by, sort_by, sort_order)
    service = TicketService(db)
    for item in items:
        item.unread_count = service.repo.unread_count(item.id, user.id)
    return TicketList(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=TicketOut, status_code=201)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db), user=Depends(current_user)):
    return TicketService(db).create_ticket(payload, user.id)


@router.get("/{ticket_id}", response_model=TicketDetail)
def get_ticket(ticket_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    ticket = TicketService(db)._ticket(ticket_id)
    if not can_view_ticket(user, ticket):
        raise AppError("Ticket not found", 404, "ticket_not_found")
    db.query(TicketMessage).filter(
        TicketMessage.ticket_id == ticket_id,
        TicketMessage.author_id != user.id,
        TicketMessage.read_at.is_(None),
    ).update({"read_at": datetime.now(timezone.utc)})
    db.commit()
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: int, payload: TicketUpdate, db: Session = Depends(get_db), user=Depends(current_user)):
    ticket = TicketService(db)._ticket(ticket_id)
    if not can_view_ticket(user, ticket):
        raise AppError("Ticket not found", 404, "ticket_not_found")
    return TicketService(db).update_ticket(ticket_id, payload)


@router.post("/{ticket_id}/assign", response_model=TicketOut)
def assign_ticket(
    ticket_id: int,
    payload: TicketAssign,
    db: Session = Depends(get_db),
    user=Depends(require_roles("IT Admin")),
):
    ticket = TicketService(db)._ticket(ticket_id)
    if ticket.status == TicketStatus.CLOSED:
        raise AppError("Ticket is closed", 400, "ticket_closed")
    return TicketService(db).assign_ticket(ticket_id, payload, user.id)


@router.post("/{ticket_id}/status", response_model=TicketOut)
def change_status(
    ticket_id: int,
    payload: TicketStatusChange,
    db: Session = Depends(get_db),
    user=Depends(require_roles("IT Team", "IT Admin")),
):
    ticket = TicketService(db)._ticket(ticket_id)
    if ticket.status == TicketStatus.CLOSED:
        raise AppError("Ticket is closed", 400, "ticket_closed")
    if payload.status == TicketStatus.CLOSED and user.role != "IT Admin":
        raise AppError("Only IT Admin can close tickets", 403, "close_requires_admin")
    return TicketService(db).change_status(ticket_id, payload, user.id)


@router.post("/{ticket_id}/messages", response_model=TicketMessageOut, status_code=201)
def add_message(ticket_id: int, payload: TicketMessageCreate, db: Session = Depends(get_db), user=Depends(current_user)):
    ticket = TicketService(db)._ticket(ticket_id)
    if not can_view_ticket(user, ticket):
        raise AppError("Ticket not found", 404, "ticket_not_found")
    if ticket.status == TicketStatus.CLOSED:
        raise AppError("Ticket is closed", 400, "ticket_closed")
    return TicketService(db).add_message(ticket_id, payload, user.id)


@router.post("/{ticket_id}/attachments", response_model=AttachmentOut, status_code=201)
async def add_attachment(
    ticket_id: int,
    file: UploadFile = File(...),
    message_id: int | None = None,
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    ticket = TicketService(db)._ticket(ticket_id)
    if not can_view_ticket(user, ticket):
        raise AppError("Ticket not found", 404, "ticket_not_found")
    if ticket.status == TicketStatus.CLOSED:
        raise AppError("Ticket is closed", 400, "ticket_closed")
    return await TicketService(db).add_attachment(ticket_id, user.id, file, message_id)


@router.get("/attachments/{attachment_id}")
def download_attachment(attachment_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    from app.models.ticket import TicketAttachment

    attachment = db.get(TicketAttachment, attachment_id)
    if not attachment:
        raise AppError("Attachment not found", 404, "attachment_not_found")
    ticket = TicketService(db)._ticket(attachment.ticket_id)
    if not can_view_ticket(user, ticket):
        raise AppError("Attachment not found", 404, "attachment_not_found")
    return FileResponse(attachment.file_path, media_type=attachment.content_type, filename=attachment.original_name)
