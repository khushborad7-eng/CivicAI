"""Issue, Category, Media, Location (PostGIS + lat/lng), StatusHistory, Assignment, and Relationship models."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.types import TypeDecorator, UserDefinedType

from app.core.config import settings
from app.database.session import Base
from app.models.enums import IssuePriority, IssueStatus, MediaType, RelationshipType
from app.models.user import new_uuid, utcnow


class OptionalGeographyPoint(TypeDecorator):
    """Uses PostGIS Geography(POINT, 4326) on PostgreSQL when enabled, or WKT Text on SQLite."""

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql" and settings.USE_POSTGIS:
            from geoalchemy2 import Geography
            return dialect.type_descriptor(Geography(geometry_type="POINT", srid=4326))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        return value

    def process_result_value(self, value, dialect):
        return value


class IssueCategory(Base):
    __tablename__ = "issue_categories"

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(100), unique=True, nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    icon = Column(String(50), default="AlertCircle", nullable=False)
    color = Column(String(20), default="#2563EB", nullable=False)
    default_department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    default_priority = Column(SAEnum(IssuePriority), default=IssuePriority.MEDIUM, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    issues = relationship("Issue", back_populates="category")


class Issue(Base):
    __tablename__ = "issues"

    id = Column(String(36), primary_key=True, default=new_uuid)
    reference_code = Column(String(24), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    language = Column(String(10), default="en", nullable=False)
    reporter_id = Column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    category_id = Column(String(36), ForeignKey("issue_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(SAEnum(IssueStatus), default=IssueStatus.SUBMITTED, nullable=False, index=True)
    priority = Column(SAEnum(IssuePriority), default=IssuePriority.MEDIUM, nullable=False, index=True)
    severity_score = Column(Float, default=0.5, nullable=False)
    affected_area_info = Column(String(255), nullable=True)
    ai_suggested_category = Column(String(100), nullable=True)
    ai_summary = Column(Text, nullable=True)
    ai_keywords_json = Column(Text, nullable=True)
    verification_score = Column(Float, default=0.0, nullable=False)
    confirmations_count = Column(Integer, default=0, nullable=False)
    flags_count = Column(Integer, default=0, nullable=False)
    followers_count = Column(Integer, default=0, nullable=False)
    support_count = Column(Integer, default=0, nullable=False)
    is_public = Column(Boolean, default=True, nullable=False)
    is_flagged = Column(Boolean, default=False, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    reporter = relationship("User", back_populates="reported_issues", foreign_keys=[reporter_id])
    category = relationship("IssueCategory", back_populates="issues")
    assigned_department = relationship("Department", back_populates="issues")
    location = relationship("IssueLocation", back_populates="issue", uselist=False, cascade="all, delete-orphan")
    media = relationship("IssueMedia", back_populates="issue", cascade="all, delete-orphan")
    status_history = relationship(
        "IssueStatusHistory",
        back_populates="issue",
        order_by="IssueStatusHistory.created_at",
        cascade="all, delete-orphan",
    )
    assignments = relationship("IssueAssignment", back_populates="issue", cascade="all, delete-orphan")
    verifications = relationship("CommunityVerification", back_populates="issue", cascade="all, delete-orphan")
    comments = relationship("IssueComment", back_populates="issue", cascade="all, delete-orphan")
    ai_results = relationship("AIAnalysisResult", back_populates="issue", cascade="all, delete-orphan")
    ml_predictions = relationship("MLPrediction", back_populates="issue", cascade="all, delete-orphan")


class IssueLocation(Base):
    __tablename__ = "issue_locations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), unique=True, nullable=False)
    latitude = Column(Float, nullable=False, index=True)
    longitude = Column(Float, nullable=False, index=True)
    address = Column(String(350), nullable=False)
    ward_area = Column(String(120), nullable=True, index=True)
    city = Column(String(100), default="Ahmedabad", nullable=False)
    postal_code = Column(String(20), nullable=True)
    geom = Column(OptionalGeographyPoint(), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    issue = relationship("Issue", back_populates="location")

    __table_args__ = (Index("ix_issue_locations_lat_lng", "latitude", "longitude"),)


class IssueMedia(Base):
    __tablename__ = "issue_media"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    media_type = Column(SAEnum(MediaType), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    public_url = Column(String(500), nullable=False)
    annotated_url = Column(String(500), nullable=True)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    is_flagged = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    issue = relationship("Issue", back_populates="media")


class IssueStatusHistory(Base):
    __tablename__ = "issue_status_history"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_status = Column(SAEnum(IssueStatus), nullable=True)
    new_status = Column(SAEnum(IssueStatus), nullable=False)
    updated_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    explanation = Column(Text, nullable=True)
    evidence_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    issue = relationship("Issue", back_populates="status_history")


class IssueAssignment(Base):
    __tablename__ = "issue_assignments"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False)
    staff_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    work_instructions = Column(Text, nullable=True)
    progress_notes = Column(Text, nullable=True)
    completion_summary = Column(Text, nullable=True)
    resolution_approved = Column(Boolean, default=False, nullable=False)
    approved_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    assigned_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    issue = relationship("Issue", back_populates="assignments")


class IssueRelationship(Base):
    __tablename__ = "issue_relationships"

    id = Column(String(36), primary_key=True, default=new_uuid)
    source_issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    target_issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    relationship_type = Column(SAEnum(RelationshipType), nullable=False)
    similarity_score = Column(Float, default=0.0, nullable=False)
    created_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
