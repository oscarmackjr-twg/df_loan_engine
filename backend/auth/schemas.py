from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr


class UserRole(str, Enum):
    admin = 'admin'
    analyst = 'analyst'
    sales_team = 'sales_team'


class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: str | None = None
    role: UserRole = UserRole.analyst
    sales_team_id: int | None = None


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = None
    role: UserRole | None = None
    sales_team_id: int | None = None
    is_active: bool | None = None
    password: str | None = None


class UserResponse(UserBase):
    id: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'
    user: UserResponse
