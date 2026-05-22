from datetime import datetime, timedelta, timezone

from sqlalchemy import asc, desc, func, select
from sqlalchemy.orm import Session

from app.models.enums import MessageType, TicketStatus
from app.models.ticket import Branch, Category, Department, PrioritySLA, Ticket, TicketAttachment, TicketMessage
from app.schemas.ticket import TicketCreate, TicketUpdate


class TicketRepository:
    def __init__(self, db: Session):
        self.db = db

    def next_ticket_number(self) -> str:
        count = self.db.scalar(select(func.count(Ticket.id))) or 0
        return f"HD-{datetime.now(timezone.utc):%Y%m}-{count + 1:06d}"

    def create(self, payload: TicketCreate, user_id: int) -> Ticket:
        sla = self.db.scalar(select(PrioritySLA).where(PrioritySLA.priority == payload.priority.value))
        category = self.db.get(Category, payload.category_id)
        sla_hours = sla.response_hours if sla else (category.sla_hours if category else 24)
        ticket = Ticket(
            ticket_number=self.next_ticket_number(),
            subject=payload.subject,
            description=payload.description,
            category_id=payload.category_id,
            subcategory_id=payload.subcategory_id,
            department_id=payload.department_id,
            priority=payload.priority,
            branch=payload.branch,
            created_by_id=user_id,
            due_at=datetime.now(timezone.utc) + timedelta(hours=sla_hours),
        )
        self.db.add(ticket)
        self.db.flush()
        return ticket

    def list(
        self,
        page: int,
        page_size: int,
        status: str | None,
        search: str | None,
        priority: str | None = None,
        assigned_to: int | None = None,
        created_by: int | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Ticket], int]:
        query = select(Ticket).where(Ticket.deleted_at.is_(None))
        if status:
            query = query.where(Ticket.status == status)
        if priority:
            query = query.where(Ticket.priority == priority)
        if assigned_to:
            query = query.where(Ticket.assigned_engineer_id == assigned_to)
        if created_by:
            query = query.where(Ticket.created_by_id == created_by)
        if search:
            like = f"%{search}%"
            query = query.where((Ticket.subject.like(like)) | (Ticket.ticket_number.like(like)))
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        sort_column = getattr(Ticket, sort_by, Ticket.created_at)
        direction = asc if sort_order == "asc" else desc
        items = self.db.scalars(query.order_by(direction(sort_column)).offset((page - 1) * page_size).limit(page_size)).all()
        return list(items), total

    def get(self, ticket_id: int) -> Ticket | None:
        return self.db.get(Ticket, ticket_id)

    def update(self, ticket: Ticket, payload: TicketUpdate) -> Ticket:
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(ticket, key, value)
        self.db.flush()
        return ticket

    def assign(self, ticket: Ticket, engineer_id: int) -> Ticket:
        ticket.assigned_engineer_id = engineer_id
        ticket.status = TicketStatus.ASSIGNED
        self.db.flush()
        return ticket

    def change_status(self, ticket: Ticket, status: TicketStatus) -> Ticket:
        ticket.status = status
        if status == TicketStatus.CLOSED:
            ticket.closed_at = datetime.now(timezone.utc)
        self.db.flush()
        return ticket

    def add_message(self, ticket_id: int, author_id: int, body: str, message_type: MessageType) -> TicketMessage:
        message = TicketMessage(ticket_id=ticket_id, author_id=author_id, body=body, message_type=message_type)
        self.db.add(message)
        self.db.flush()
        return message

    def unread_count(self, ticket_id: int, user_id: int) -> int:
        return self.db.scalar(
            select(func.count(TicketMessage.id)).where(
                TicketMessage.ticket_id == ticket_id,
                TicketMessage.author_id != user_id,
                TicketMessage.read_at.is_(None),
            )
        ) or 0

    def add_attachment(self, attachment: TicketAttachment) -> TicketAttachment:
        self.db.add(attachment)
        self.db.flush()
        return attachment


class AdminRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_categories(self) -> list[Category]:
        return list(self.db.scalars(select(Category).where(Category.deleted_at.is_(None)).order_by(Category.name)))

    def create_category(self, name: str, parent_id: int | None, sla_hours: int) -> Category:
        category = Category(name=name, parent_id=parent_id, sla_hours=sla_hours)
        self.db.add(category)
        self.db.flush()
        return category

    def update_category(self, category: Category, name: str | None, sla_hours: int | None) -> Category:
        if name is not None:
            category.name = name
        if sla_hours is not None:
            category.sla_hours = sla_hours
        self.db.flush()
        return category

    def delete_category(self, category: Category) -> None:
        category.deleted_at = datetime.now(timezone.utc)
        category.is_active = False
        self.db.flush()

    def list_departments(self) -> list[Department]:
        return list(self.db.scalars(select(Department).where(Department.deleted_at.is_(None)).order_by(Department.name)))

    def create_department(self, name: str) -> Department:
        department = Department(name=name)
        self.db.add(department)
        self.db.flush()
        return department

    def delete_department(self, department: Department) -> None:
        department.deleted_at = datetime.now(timezone.utc)
        department.is_active = False
        self.db.flush()

    def list_branches(self) -> list[Branch]:
        return list(self.db.scalars(select(Branch).where(Branch.deleted_at.is_(None)).order_by(Branch.name)))

    def create_branch(self, name: str) -> Branch:
        branch = Branch(name=name)
        self.db.add(branch)
        self.db.flush()
        return branch

    def delete_branch(self, branch: Branch) -> None:
        branch.deleted_at = datetime.now(timezone.utc)
        branch.is_active = False
        self.db.flush()

    def list_priority_slas(self) -> list[PrioritySLA]:
        return list(self.db.scalars(select(PrioritySLA).where(PrioritySLA.deleted_at.is_(None)).order_by(PrioritySLA.priority)))

    def upsert_priority_sla(self, priority: str, response_hours: int) -> PrioritySLA:
        sla = self.db.scalar(select(PrioritySLA).where(PrioritySLA.priority == priority))
        if not sla:
            sla = PrioritySLA(priority=priority)
            self.db.add(sla)
        sla.response_hours = response_hours
        self.db.flush()
        return sla
