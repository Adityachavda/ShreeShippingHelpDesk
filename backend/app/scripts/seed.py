from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.enums import RoleName
from app.models.ticket import Branch, Category, Department, PrioritySLA
from app.models.user import Role
from app.repositories.users import UserRepository

DEFAULT_CATEGORIES = ["ERP Issue", "Printer", "Laptop", "Network", "Email", "Server", "Internet", "CCTV", "Hardware", "Software", "New Requirement"]
DEFAULT_DEPARTMENTS = ["Accounts", "Administration", "HR", "IT", "Operations", "Sales"]
DEFAULT_BRANCHES = ["Head Office", "Factory", "Warehouse"]
DEFAULT_PRIORITY_SLAS = {"Low": 8, "Medium": 6, "High": 4, "Critical": 2}


def seed() -> None:
    db = SessionLocal()
    try:
        for role in RoleName:
            if not db.query(Role).filter_by(name=role.value).first():
                db.add(Role(name=role.value, description=f"{role.value} access"))
        for name in DEFAULT_CATEGORIES:
            if not db.query(Category).filter_by(name=name).first():
                db.add(Category(name=name, sla_hours=24))
        for name in DEFAULT_DEPARTMENTS:
            if not db.query(Department).filter_by(name=name).first():
                db.add(Department(name=name))
        for name in DEFAULT_BRANCHES:
            if not db.query(Branch).filter_by(name=name).first():
                db.add(Branch(name=name))
        for priority, hours in DEFAULT_PRIORITY_SLAS.items():
            sla = db.query(PrioritySLA).filter_by(priority=priority).first()
            if not sla:
                db.add(PrioritySLA(priority=priority, response_hours=hours))
            else:
                sla.response_hours = hours
        UserRepository(db).create_or_update_local_admin("admin", hash_password("admin111"))
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
