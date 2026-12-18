"""Community verification, comments, followers, support, and citizen feedback models."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.enums import VerificationAction
from app.models.user import new_uuid, utcnow


class CommunityVerification(Base):
    __tablename__ = "community_verifications"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(SAEnum(VerificationAction), nullable=False)
    comment = Column(Text, nullable=True)
    evidence_url = Column(String(500), nullable=True)
    voter_latitude = Column(Float, nullable=True)
    voter_longitude = Column(Float, nullable=True)
    distance_meters = Column(Float, nullable=True)
    weight = Column(Float, default=1.0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_disputed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    issue = relationship("Issue", back_populates="verifications")

    __table_args__ = (
        UniqueConstraint("issue_id", "user_id", name="uq_verification_issue_user"),
    )


class VerificationHistory(Base):
    __tablename__ = "verification_history"

    id = Column(String(36), primary_key=True, default=new_uuid)
    verification_id = Column(
        String(36), ForeignKey("community_verifications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action = Column(SAEnum(VerificationAction), nullable=False)
    note = Column(Text, nullable=True)
    suspicious_flag = Column(Boolean, default=False, nullable=False)
    reviewed_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class IssueComment(Base):
    __tablename__ = "issue_comments"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    parent_comment_id = Column(String(36), ForeignKey("issue_comments.id", ondelete="SET NULL"), nullable=True)
    content = Column(Text, nullable=False)
    is_moderator_announcement = Column(Boolean, default=False, nullable=False)
    is_flagged = Column(Boolean, default=False, nullable=False)
    is_hidden = Column(Boolean, default=False, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    issue = relationship("Issue", back_populates="comments")


class IssueFollower(Base):
    __tablename__ = "issue_followers"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (UniqueConstraint("issue_id", "user_id", name="uq_follower_issue_user"),)


class IssueSupport(Base):
    __tablename__ = "issue_support"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (UniqueConstraint("issue_id", "user_id", name="uq_support_issue_user"),)


class CitizenFeedback(Base):
    __tablename__ = "citizen_feedback"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    rating = Column(Integer, nullable=False)
    is_actually_resolved = Column(Boolean, default=True, nullable=False)
    request_reopen = Column(Boolean, default=False, nullable=False)
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
