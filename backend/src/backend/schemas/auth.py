from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class SignUpRequest(BaseModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str | None = Field(
        default=None, min_length=1, max_length=50
    )


class SignInRequest(BaseModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str | None = None
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserResponse
    expires_at: datetime
