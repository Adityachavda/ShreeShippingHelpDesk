from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.models.enums import MessageType, RoleName
from app.models.ticket import TicketAttachment
from app.models.notification import Notification
from datetime import datetime, timezone
from sqlalchemy import select
from app.models.user import User
from app.repositories.tickets import TicketRepository
from app.schemas.ticket import TicketAssign, TicketCreate, TicketMessageCreate, TicketStatusChange, TicketUpdate

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".docx", ".xlsx"}
BLOCKED_EXTENSIONS = {
    ".bat",
    ".cmd",
    ".com",
    ".dll",
    ".exe",
    ".hta",
    ".jar",
    ".js",
    ".msi",
    ".php",
    ".ps1",
    ".scr",
    ".sh",
    ".vbs",
}
ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


class TicketService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TicketRepository(db)

    def list_tickets(self, page: int, page_size: int, status: str | None, search: str | None, priority: str | None, assigned_to: int | None, created_by: int | None, sort_by: str, sort_order: str):
        return self.repo.list(page, min(page_size, 100), status, search, priority, assigned_to, created_by, sort_by, sort_order)

    def create_ticket(self, payload: TicketCreate, user_id: int):
        ticket = self.repo.create(payload, user_id)
        self.repo.add_message(ticket.id, user_id, payload.description, MessageType.REPLY)
        self._notify_ticket_created(ticket, user_id)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def update_ticket(self, ticket_id: int, payload: TicketUpdate):
        ticket = self._ticket(ticket_id)
        self.repo.update(ticket, payload)
        self.db.commit()
        return ticket

    def assign_ticket(self, ticket_id: int, payload: TicketAssign, actor_id: int):
        ticket = self._ticket(ticket_id)
        engineer = self.db.get(User, payload.assigned_engineer_id)
        it_roles = {RoleName.IT_TEAM.value, RoleName.IT_ADMIN.value}
        if not engineer or engineer.role not in it_roles:
            raise AppError("Ticket can only be assigned to an IT user", 400, "invalid_assignee")
        self.repo.assign(ticket, payload.assigned_engineer_id)
        self.repo.add_message(
            ticket.id,
            actor_id,
            f"Assigned to {engineer.full_name or engineer.username}",
            MessageType.STATUS_CHANGE,
        )
        self.db.add(
            Notification(
                user_id=payload.assigned_engineer_id,
                title=f"Ticket assigned {ticket.ticket_number}",
                message=ticket.subject,
                event_type="ticket_assigned",
                entity_type="ticket",
                entity_id=ticket.id,
            )
        )
        self.db.commit()
        return ticket

    def change_status(self, ticket_id: int, payload: TicketStatusChange, actor_id: int):
        ticket = self._ticket(ticket_id)
        old_status = ticket.status
        self.repo.change_status(ticket, payload.status)
        note = payload.note or f"Status changed from {old_status.value} to {payload.status.value}"
        self.repo.add_message(ticket.id, actor_id, note, MessageType.STATUS_CHANGE)
        self.db.commit()
        return ticket

    def add_message(self, ticket_id: int, payload: TicketMessageCreate, author_id: int):
        ticket = self._ticket(ticket_id)
        message = self.repo.add_message(ticket_id, author_id, payload.body, payload.message_type)
        author = self.db.get(User, author_id)
        if not ticket.first_response_at and author and author.role in {RoleName.IT_TEAM.value, RoleName.IT_ADMIN.value} and ticket.created_by_id != author_id:
            ticket.first_response_at = datetime.now(timezone.utc)
        self._notify_message(ticket, author_id)
        self.db.commit()
        self.db.refresh(message)
        return message

    async def add_attachment(self, ticket_id: int, uploaded_by_id: int, file: UploadFile, message_id: int | None = None):
        self._ticket(ticket_id)
        original_name = Path(file.filename or "").name
        suffixes = [suffix.lower() for suffix in Path(original_name).suffixes]
        ext = suffixes[-1] if suffixes else ""
        if any(suffix in BLOCKED_EXTENSIONS for suffix in suffixes):
            raise AppError("Unsupported file type", 400, "invalid_upload_type")
        if ext not in ALLOWED_EXTENSIONS or file.content_type not in ALLOWED_CONTENT_TYPES:
            raise AppError("Unsupported file type", 400, "invalid_upload_type")
        data = await file.read()
        max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
        if len(data) > max_bytes:
            raise AppError("File too large", 400, "upload_too_large")
        if not data:
            raise AppError("File is empty", 400, "empty_upload")
        if file.content_type == "image/png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise AppError("Invalid PNG file", 400, "invalid_upload_content")
        if file.content_type == "image/jpeg" and not data.startswith(b"\xff\xd8\xff"):
            raise AppError("Invalid JPEG file", 400, "invalid_upload_content")
        if file.content_type == "application/pdf" and not data.startswith(b"%PDF"):
            raise AppError("Invalid PDF file", 400, "invalid_upload_content")
        settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid4().hex}{ext}"
        target = settings.UPLOAD_DIR / stored_name
        target.write_bytes(data)
        attachment = TicketAttachment(
            ticket_id=ticket_id,
            message_id=message_id,
            uploaded_by_id=uploaded_by_id,
            original_name=original_name or stored_name,
            stored_name=stored_name,
            file_path=str(target),
            content_type=file.content_type or "application/octet-stream",
            file_size=len(data),
        )
        self.repo.add_attachment(attachment)
        self.db.commit()
        return attachment

    def _notify_message(self, ticket, author_id: int) -> None:
        recipients = {ticket.created_by_id, ticket.assigned_engineer_id}
        admin_ids = self.db.scalars(select(User.id).where(User.role == RoleName.IT_ADMIN.value, User.is_active.is_(True))).all()
        recipients.update(admin_ids)
        recipients.discard(None)
        recipients.discard(author_id)
        for user_id in recipients:
            self.db.add(
                Notification(
                    user_id=user_id,
                    title=f"New reply on {ticket.ticket_number}",
                    message=ticket.subject,
                    event_type="new_reply",
                    entity_type="ticket",
                    entity_id=ticket.id,
                )
            )

    def _notify_ticket_created(self, ticket, author_id: int) -> None:
        admin_ids = self.db.scalars(
            select(User.id).where(
                User.role == RoleName.IT_ADMIN.value,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        ).all()
        for user_id in set(admin_ids):
            if user_id == author_id:
                continue
            self.db.add(
                Notification(
                    user_id=user_id,
                    title=f"New ticket {ticket.ticket_number}",
                    message=ticket.subject,
                    event_type="ticket_created",
                    entity_type="ticket",
                    entity_id=ticket.id,
                )
            )

    def _ticket(self, ticket_id: int):
        ticket = self.repo.get(ticket_id)
        if not ticket or ticket.deleted_at:
            raise AppError("Ticket not found", 404, "ticket_not_found")
        return ticket
