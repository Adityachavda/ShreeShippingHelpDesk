from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin
from app.models.enums import MessageType, TicketPriority, TicketStatus


class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)


class Branch(Base, TimestampMixin):
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)


class PrioritySLA(Base, TimestampMixin):
    __tablename__ = "priority_slas"

    id: Mapped[int] = mapped_column(primary_key=True)
    priority: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    response_hours: Mapped[int] = mapped_column(default=4)


class Category(Base, TimestampMixin):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    sla_hours: Mapped[int] = mapped_column(default=24)

    parent = relationship("Category", remote_side=[id])


class Ticket(Base, TimestampMixin):
    __tablename__ = "tickets"
    __table_args__ = (
        Index("ix_tickets_status_priority", "status", "priority"),
        Index("ix_tickets_branch_department", "branch", "department_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_number: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    subject: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[TicketPriority] = mapped_column(Enum(TicketPriority), index=True)
    status: Mapped[TicketStatus] = mapped_column(Enum(TicketStatus), default=TicketStatus.OPEN, index=True)
    branch: Mapped[str | None] = mapped_column(String(120), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    subcategory_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), index=True)
    assigned_engineer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    first_response_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    category = relationship("Category", foreign_keys=[category_id])
    subcategory = relationship("Category", foreign_keys=[subcategory_id])
    department = relationship("Department")
    assigned_engineer = relationship("User", foreign_keys=[assigned_engineer_id])
    created_by = relationship("User", foreign_keys=[created_by_id])
    messages = relationship("TicketMessage", back_populates="ticket", lazy="selectin")
    attachments = relationship("TicketAttachment", lazy="selectin")

    @property
    def created_by_name(self) -> str:
        return self.created_by.full_name or self.created_by.username if self.created_by else "-"

    @property
    def assigned_engineer_name(self) -> str | None:
        if not self.assigned_engineer:
            return None
        return self.assigned_engineer.full_name or self.assigned_engineer.username

    @property
    def category_name(self) -> str:
        return self.category.name if self.category else "-"

    @property
    def first_response_minutes(self) -> int | None:
        if not self.first_response_at:
            return None
        return int((self.first_response_at - self.created_at).total_seconds() // 60)

    @property
    def resolution_minutes(self) -> int | None:
        if not self.closed_at:
            return None
        return int((self.closed_at - self.created_at).total_seconds() // 60)


class TicketMessage(Base, TimestampMixin):
    __tablename__ = "ticket_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    message_type: Mapped[MessageType] = mapped_column(Enum(MessageType), default=MessageType.REPLY, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    ticket = relationship("Ticket", back_populates="messages")
    author = relationship("User")
    attachments = relationship("TicketAttachment", back_populates="message", lazy="selectin")

    @property
    def author_name(self) -> str:
        return self.author.full_name or self.author.username if self.author else "-"

    @property
    def author_role(self) -> str:
        return self.author.role if self.author else "Employee"


class TicketAttachment(Base, TimestampMixin):
    __tablename__ = "ticket_attachments"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True)
    message_id: Mapped[int | None] = mapped_column(ForeignKey("ticket_messages.id", ondelete="SET NULL"), index=True)
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    original_name: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255), unique=True)
    file_path: Mapped[str] = mapped_column(String(600))
    content_type: Mapped[str] = mapped_column(String(120))
    file_size: Mapped[int]

    message = relationship("TicketMessage", back_populates="attachments")
    uploaded_by = relationship("User")

    @property
    def download_url(self) -> str:
        return f"/api/v1/tickets/attachments/{self.id}"

    @property
    def uploaded_by_name(self) -> str:
        return self.uploaded_by.full_name or self.uploaded_by.username if self.uploaded_by else "-"
