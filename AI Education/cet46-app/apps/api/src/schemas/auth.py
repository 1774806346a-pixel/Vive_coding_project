from __future__ import annotations

from pydantic import BaseModel, Field

from src.schemas.common import Role


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=64)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=64)


class AuthTokens(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RegisterResponse(AuthTokens):
    user_id: str


class LoginResponse(AuthTokens):
    user_id: str


class UserPublic(BaseModel):
    user_id: str
    email: str
    role: Role
    tenant_id: str
    profile_completed: bool = False
