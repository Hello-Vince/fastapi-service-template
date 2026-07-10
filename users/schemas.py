"""User request / response DTOs."""

from pydantic import BaseModel, EmailStr, Field

from shared.schemas import UtcDatetime


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    tenant_id: str = Field(min_length=1, max_length=64)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str
    tenant_id: str
    is_active: bool
    version: int
    created_at: UtcDatetime
    updated_at: UtcDatetime
