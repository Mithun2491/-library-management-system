from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.user import MembershipCategory, UserRole


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    membership_category: MembershipCategory


class EmailVerifyRequest(BaseModel):
    email: EmailStr
    code: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: UserRole
    is_email_verified: bool
    membership_category: MembershipCategory | None
    is_suspended: bool
    strike_count: int
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class UserSuspendRequest(BaseModel):
    is_suspended: bool
