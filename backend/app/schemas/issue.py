"""Pydantic schemas for issues, locations, media, timelines, and assignments."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.models.enums import IssuePriority, IssueStatus, MediaType


class IssueLocationIn(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    address: str = Field(..., min_length=3, max_length=350)
    ward_area: Optional[str] = Field(default=None, max_length=120)
    city: str = Field(default="Ahmedabad", max_length=100)
    postal_code: Optional[str] = Field(default=None, max_length=20)


class IssueCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=4000)
    category_id: str
    language: str = Field(default="en", pattern=r"^(en|hi|gu)$")
    priority: Optional[IssuePriority] = None
    affected_area_info: Optional[str] = Field(default=None, max_length=255)
    location: IssueLocationIn
    apply_ai_suggestions: bool = True


class IssueStatusUpdateIn(BaseModel):
    new_status: IssueStatus
    explanation: Optional[str] = Field(default=None, max_length=1000)
    evidence_url: Optional[str] = Field(default=None, max_length=500)


class IssueAssignIn(BaseModel):
    department_id: str
    staff_user_id: Optional[str] = None
    work_instructions: Optional[str] = Field(default=None, max_length=2000)


class StaffProgressUpdateIn(BaseModel):
    status: IssueStatus
    progress_notes: Optional[str] = Field(default=None, max_length=2000)
    completion_summary: Optional[str] = Field(default=None, max_length=2000)


class IssueMediaOut(BaseModel):
    id: str
    media_type: MediaType
    file_name: str
    public_url: str
    annotated_url: Optional[str] = None
    mime_type: str
    file_size_bytes: int
    created_at: datetime

    class Config:
        from_attributes = True


class IssueLocationOut(BaseModel):
    latitude: float
    longitude: float
    address: str
    ward_area: Optional[str] = None
    city: str

    class Config:
        from_attributes = True


class IssueStatusHistoryOut(BaseModel):
    id: str
    previous_status: Optional[IssueStatus] = None
    new_status: IssueStatus
    updated_by_id: Optional[str] = None
    explanation: Optional[str] = None
    evidence_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class IssueSummaryOut(BaseModel):
    id: str
    reference_code: str
    title: str
    description: str
    status: IssueStatus
    priority: IssuePriority
    category_id: str
    category_name: Optional[str] = None
    assigned_department_id: Optional[str] = None
    assigned_department_name: Optional[str] = None
    reporter_username: Optional[str] = None
    confirmations_count: int
    flags_count: int
    followers_count: int
    support_count: int
    verification_score: float
    ai_suggested_category: Optional[str] = None
    ai_summary: Optional[str] = None
    location: Optional[IssueLocationOut] = None
    media: List[IssueMediaOut] = []
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


class IssueDetailOut(IssueSummaryOut):
    language: str
    severity_score: float
    affected_area_info: Optional[str] = None
    ai_keywords: List[str] = []
    status_history: List[IssueStatusHistoryOut] = []
    assignments: List[Dict[str, Any]] = []
    ai_results: List[Dict[str, Any]] = []
    ml_predictions: List[Dict[str, Any]] = []


class PaginatedIssuesOut(BaseModel):
    items: List[IssueSummaryOut]
    total: int
    page: int
    page_size: int
