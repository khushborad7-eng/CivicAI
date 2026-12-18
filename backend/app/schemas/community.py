"""Pydantic schemas for community verification, comments, duplicates, feedback, and AI endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.models.enums import VerificationAction


class VerificationSubmitIn(BaseModel):
    action: VerificationAction
    comment: Optional[str] = Field(default=None, max_length=1000)
    evidence_url: Optional[str] = Field(default=None, max_length=500)
    voter_latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    voter_longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class VerificationOut(BaseModel):
    id: str
    issue_id: str
    user_id: str
    username: Optional[str] = None
    action: VerificationAction
    comment: Optional[str] = None
    evidence_url: Optional[str] = None
    distance_meters: Optional[float] = None
    weight: float
    is_disputed: bool
    created_at: datetime


class CommentCreateIn(BaseModel):
    content: str = Field(..., min_length=2, max_length=2000)
    parent_comment_id: Optional[str] = None
    is_moderator_announcement: bool = False


class CommentOut(BaseModel):
    id: str
    issue_id: str
    user_id: str
    username: str
    role: str
    content: str
    is_moderator_announcement: bool
    is_flagged: bool
    created_at: datetime


class DuplicateCheckIn(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=4000)
    category_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    max_distance_meters: float = Field(default=500.0, ge=50, le=5000)


class DuplicateLinkIn(BaseModel):
    source_issue_id: str
    target_issue_id: str
    notes: Optional[str] = Field(default=None, max_length=500)


class CitizenFeedbackIn(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    is_actually_resolved: bool = True
    request_reopen: bool = False
    comments: Optional[str] = Field(default=None, max_length=1000)


class NLPAnalyzeIn(BaseModel):
    text: str = Field(..., min_length=3, max_length=4000)
    language: Optional[str] = Field(default=None, pattern=r"^(en|hi|gu)$")


class GenerativeReportAssistIn(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=4000)
    language: str = Field(default="en", pattern=r"^(en|hi|gu)$")


class CommunityChatIn(BaseModel):
    message: str = Field(..., min_length=2, max_length=1500)
    language: str = Field(default="en", pattern=r"^(en|hi|gu)$")
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class AdminAIQuestionIn(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)


class PriorityPredictIn(BaseModel):
    category_name: str
    severity_score: float = Field(default=0.5, ge=0.0, le=1.0)
    ai_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    confirmations_count: int = Field(default=0, ge=0)
    support_count: int = Field(default=0, ge=0)
    recurring_area_count: int = Field(default=0, ge=0)
    description_urgency: float = Field(default=0.5, ge=0.0, le=1.0)
