from enum import StrEnum


class RoleName(StrEnum):
    EMPLOYEE = "Employee"
    IT_TEAM = "IT Team"
    IT_ADMIN = "IT Admin"
    MANAGEMENT = "Management"


class TicketPriority(StrEnum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TicketStatus(StrEnum):
    OPEN = "Open"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    WAITING_USER = "Waiting User"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


class MessageType(StrEnum):
    REPLY = "Reply"
    INTERNAL_NOTE = "Internal Note"
    STATUS_CHANGE = "Status Change"
