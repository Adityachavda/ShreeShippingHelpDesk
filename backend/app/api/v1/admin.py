from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_roles
from app.core.database import get_db
from app.core.exceptions import AppError
from app.repositories.tickets import AdminRepository
from app.repositories.users import UserRepository
from app.core.security import hash_password
from app.schemas.admin import (
    AdminUserOut,
    AdminUserCreate,
    AdminUserUpdate,
    BranchCreate,
    BranchOut,
    CategoryCreate,
    CategoryOut,
    DepartmentCreate,
    DepartmentOut,
    PrioritySLAOut,
    PrioritySLAUpdate,
)
from app.models.ticket import Category, Department, Branch

router = APIRouter()
admin_user = Depends(require_roles("IT Admin"))


@router.get("/categories", response_model=list[CategoryOut])
def categories(db: Session = Depends(get_db), user=Depends(current_user)):
    return AdminRepository(db).list_categories()


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db), user=admin_user):
    repo = AdminRepository(db)
    category = repo.create_category(payload.name, payload.parent_id, payload.sla_hours)
    db.commit()
    return category


@router.patch("/categories/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, payload: CategoryCreate, db: Session = Depends(get_db), user=admin_user):
    repo = AdminRepository(db)
    category = db.get(Category, category_id)
    if not category:
        raise AppError("Category not found", 404, "category_not_found")
    updated = repo.update_category(category, payload.name, payload.sla_hours)
    db.commit()
    return updated


@router.delete("/categories/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db), user=admin_user):
    repo = AdminRepository(db)
    category = db.get(Category, category_id)
    if not category:
        raise AppError("Category not found", 404, "category_not_found")
    repo.delete_category(category)
    db.commit()
    return {"status": "ok"}


@router.get("/departments", response_model=list[DepartmentOut])
def departments(db: Session = Depends(get_db), user=Depends(current_user)):
    return AdminRepository(db).list_departments()


@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db), user=admin_user):
    repo = AdminRepository(db)
    department = repo.create_department(payload.name)
    db.commit()
    return department


@router.patch("/departments/{department_id}", response_model=DepartmentOut)
def update_department(department_id: int, payload: DepartmentCreate, db: Session = Depends(get_db), user=admin_user):
    department = db.get(Department, department_id)
    if not department:
        raise AppError("Department not found", 404, "department_not_found")
    department.name = payload.name
    db.commit()
    return department


@router.delete("/departments/{department_id}")
def delete_department(department_id: int, db: Session = Depends(get_db), user=admin_user):
    repo = AdminRepository(db)
    department = db.get(Department, department_id)
    if not department:
        raise AppError("Department not found", 404, "department_not_found")
    repo.delete_department(department)
    db.commit()
    return {"status": "ok"}


@router.get("/branches", response_model=list[BranchOut])
def branches(db: Session = Depends(get_db), user=Depends(current_user)):
    return AdminRepository(db).list_branches()


@router.post("/branches", response_model=BranchOut, status_code=201)
def create_branch(payload: BranchCreate, db: Session = Depends(get_db), user=admin_user):
    branch = AdminRepository(db).create_branch(payload.name)
    db.commit()
    return branch


@router.patch("/branches/{branch_id}", response_model=BranchOut)
def update_branch(branch_id: int, payload: BranchCreate, db: Session = Depends(get_db), user=admin_user):
    branch = db.get(Branch, branch_id)
    if not branch:
        raise AppError("Branch not found", 404, "branch_not_found")
    branch.name = payload.name
    db.commit()
    return branch


@router.delete("/branches/{branch_id}")
def delete_branch(branch_id: int, db: Session = Depends(get_db), user=admin_user):
    repo = AdminRepository(db)
    branch = db.get(Branch, branch_id)
    if not branch:
        raise AppError("Branch not found", 404, "branch_not_found")
    repo.delete_branch(branch)
    db.commit()
    return {"status": "ok"}


@router.delete("/priority-slas/{sla_id}")
def delete_priority_sla(sla_id: int, db: Session = Depends(get_db), user=admin_user):
    from app.models.ticket import PrioritySLA

    sla = db.get(PrioritySLA, sla_id)
    if not sla:
        raise AppError("SLA not found", 404, "sla_not_found")
    sla.deleted_at = datetime.now(timezone.utc)
    sla.is_active = False
    db.commit()
    return {"status": "ok"}


@router.get("/priority-slas", response_model=list[PrioritySLAOut])
def priority_slas(db: Session = Depends(get_db), user=admin_user):
    return AdminRepository(db).list_priority_slas()


@router.post("/priority-slas", response_model=PrioritySLAOut)
def upsert_priority_sla(payload: PrioritySLAUpdate, db: Session = Depends(get_db), user=admin_user):
    sla = AdminRepository(db).upsert_priority_sla(payload.priority, payload.response_hours)
    db.commit()
    return sla


@router.get("/users", response_model=list[AdminUserOut])
def users(search: str | None = None, db: Session = Depends(get_db), user=admin_user):
    return UserRepository(db).list_users(search)


@router.post("/users", response_model=AdminUserOut, status_code=201)
def create_user(payload: AdminUserCreate, db: Session = Depends(get_db), user=admin_user):
    password_hash = hash_password(payload.password) if payload.password and payload.role.value != "Employee" else None
    created = UserRepository(db).create_user_admin(payload.username, payload.role.value, payload.full_name, payload.branch, password_hash)
    db.commit()
    return created


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(user_id: int, payload: AdminUserUpdate, db: Session = Depends(get_db), user=admin_user):
    repo = UserRepository(db)
    target = repo.get_by_id(user_id)
    if not target:
        raise AppError("User not found", 404, "user_not_found")
    values = payload.model_dump(exclude_unset=True)
    password = values.pop("password", None)
    effective_role = values.get("role")
    effective_role = effective_role.value if hasattr(effective_role, "value") else (effective_role or target.role)
    if password and effective_role != "Employee":
        values["password_hash"] = hash_password(password)
    updated = repo.update_user_admin(target, values)
    db.commit()
    return updated
