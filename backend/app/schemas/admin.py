from pydantic import BaseModel, Field

from app.models.enums import RoleName


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    parent_id: int | None = None
    sla_hours: int = Field(24, ge=1, le=720)


class CategoryOut(BaseModel):
    id: int
    name: str
    parent_id: int | None
    sla_hours: int

    class Config:
        from_attributes = True


class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)


class DepartmentOut(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class BranchCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)


class BranchOut(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class PrioritySLAUpdate(BaseModel):
    priority: str = Field(..., max_length=40)
    response_hours: int = Field(..., ge=1, le=720)


class PrioritySLAOut(BaseModel):
    id: int
    priority: str
    response_hours: int

    class Config:
        from_attributes = True


class AdminUserOut(BaseModel):
    id: int
    username: str
    full_name: str | None
    email: str | None
    phone: str | None
    department: str | None
    branch: str | None
    role: str
    is_active: bool
    created_from_bc: bool

    class Config:
        from_attributes = True


class AdminUserUpdate(BaseModel):
    username: str | None = Field(None, min_length=2, max_length=120)
    full_name: str | None = Field(None, max_length=160)
    email: str | None = Field(None, max_length=255)
    phone: str | None = Field(None, max_length=40)
    department: str | None = Field(None, max_length=120)
    branch: str | None = Field(None, max_length=120)
    role: RoleName | None = None
    is_active: bool | None = None
    password: str | None = Field(None, min_length=6, max_length=72)


class AdminUserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=120)
    full_name: str | None = Field(None, max_length=160)
    role: RoleName = RoleName.EMPLOYEE
    branch: str | None = Field(None, max_length=120)
    password: str | None = Field(None, min_length=6, max_length=72)
