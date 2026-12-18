"""Pydantic schemas for authentication and user profiles."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

from app.models.enums import CitizenLevel, RoleName


class RegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)
    city: str = Field(default="Ahmedabad", max_length=100)
    ward_area: Optional[str] = Field(default=None, max_length=120)
    preferred_language: str = Field(default="en", pattern=r"^(en|hi|gu)$")


class LoginRequest(BaseModel):
    email_or_username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_minutes: int


class UserProfileOut(BaseModel):
    full_name: str
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    city: str
    ward_area: Optional[str] = None
    points: int
    level: CitizenLevel
    trust_score: float
    reports_submitted: int
    verifications_count: int


class UserOut(BaseModel):
    id: str
    email: str
    username: str
    role: RoleName
    is_active: bool
    preferred_language: str
    created_at: datetime
    profile: Optional[UserProfileOut] = None

    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    bio: Optional[str] = Field(default=None, max_length=500)
    city: Optional[str] = Field(default=None, max_length=100)
    ward_area: Optional[str] = Field(default=None, max_length=120)
    preferred_language: Optional[str] = Field(default=None, pattern=r"^(en|hi|gu)$")
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
