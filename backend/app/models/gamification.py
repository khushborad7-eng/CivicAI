"""Gamification models: Badges, UserBadges, RewardTransactions, and LeaderboardSnapshots."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)

from app.database.session import Base
from app.models.user import new_uuid, utcnow


class Badge(Base):
    __tablename__ = "badges"

    id = Column(String(36), primary_key=True, default=new_uuid)
    code = Column(String(60), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    description = Column(String(350), nullable=False)
    icon = Column(String(60), default="Award", nullable=False)
    color = Column(String(20), default="#2563EB", nullable=False)
    criteria_type = Column(String(60), nullable=False)
    threshold = Column(Integer, default=1, nullable=False)
    points_bonus = Column(Integer, default=25, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserBadge(Base):
    __tablename__ = "user_badges"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    badge_id = Column(String(36), ForeignKey("badges.id", ondelete="CASCADE"), nullable=False)
    awarded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),)


class RewardTransaction(Base):
    __tablename__ = "reward_transactions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="SET NULL"), nullable=True, index=True)
    action_type = Column(String(60), nullable=False)
    points_delta = Column(Integer, nullable=False)
    reason = Column(String(255), nullable=False)
    is_reversed = Column(Boolean, default=False, nullable=False)
    reversed_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class LeaderboardSnapshot(Base):
    __tablename__ = "leaderboard_snapshots"

    id = Column(String(36), primary_key=True, default=new_uuid)
    period = Column(String(30), nullable=False, index=True)  # weekly, monthly, all_time, area
    ward_area = Column(String(120), nullable=True)
    rankings_json = Column(Text, nullable=False)
    generated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
