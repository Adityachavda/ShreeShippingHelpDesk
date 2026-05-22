from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.models.enums import TicketStatus
from app.models.ticket import Ticket

router = APIRouter()


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db), user=Depends(current_user)):
    now = datetime.now(timezone.utc)
    base = select(Ticket.id).where(Ticket.deleted_at.is_(None))
    if user.role == "Employee":
        base = base.where(Ticket.created_by_id == user.id)
    elif user.role == "IT Team":
        base = base.where(Ticket.assigned_engineer_id == user.id)
    open_count = db.scalar(select(func.count()).select_from(base.where(Ticket.status != TicketStatus.CLOSED).subquery())) or 0
    closed_count = db.scalar(select(func.count()).select_from(base.where(Ticket.status == TicketStatus.CLOSED).subquery())) or 0
    assigned = db.scalar(select(func.count(Ticket.id)).where(Ticket.assigned_engineer_id == user.id, Ticket.deleted_at.is_(None))) or 0
    overdue = db.scalar(select(func.count()).select_from(base.where(Ticket.due_at < now, Ticket.status.not_in([TicketStatus.RESOLVED, TicketStatus.CLOSED])).subquery())) or 0
    pending = db.scalar(select(func.count()).select_from(base.where(Ticket.status.in_([TicketStatus.WAITING_USER, TicketStatus.ASSIGNED, TicketStatus.IN_PROGRESS])).subquery())) or 0
    return {
        "my_open_tickets": open_count,
        "total_open_tickets": open_count,
        "closed_tickets": closed_count,
        "pending_tickets": pending,
        "assigned_tickets": assigned,
        "sla_pending": open_count - overdue,
        "overdue_tickets": overdue,
    }
