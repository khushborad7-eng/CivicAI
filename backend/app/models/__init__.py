"""Export all SQLAlchemy models and enums for Alembic and application imports."""

from app.database.session import Base
from app.models.enums import (
    CitizenLevel,
    IssuePriority,
    IssueStatus,
    MediaType,
    NotificationType,
    RelationshipType,
    RoleName,
    VerificationAction,
)
from app.models.user import (
    Department,
    Moderator,
    RefreshToken,
    StaffProfile,
    User,
    UserProfile,
    UserRole,
)
from app.models.issue import (
    Issue,
    IssueAssignment,
    IssueCategory,
    IssueLocation,
    IssueMedia,
    IssueRelationship,
    IssueStatusHistory,
)
from app.models.community import (
    CitizenFeedback,
    CommunityVerification,
    IssueComment,
    IssueFollower,
    IssueSupport,
    VerificationHistory,
)
from app.models.ai_ml import AIAnalysisResult, AIModelVersion, MLPrediction
from app.models.gamification import Badge, LeaderboardSnapshot, RewardTransaction, UserBadge
from app.models.system import AuditLog, Notification, NotificationPreference, SystemSetting

__all__ = [
    "Base",
    "RoleName",
    "IssueStatus",
    "IssuePriority",
    "VerificationAction",
    "MediaType",
    "RelationshipType",
    "CitizenLevel",
    "NotificationType",
    "UserRole",
    "User",
    "UserProfile",
    "Department",
    "StaffProfile",
    "Moderator",
    "RefreshToken",
    "IssueCategory",
    "Issue",
    "IssueLocation",
    "IssueMedia",
    "IssueStatusHistory",
    "IssueAssignment",
    "IssueRelationship",
    "CommunityVerification",
    "VerificationHistory",
    "IssueComment",
    "IssueFollower",
    "IssueSupport",
    "CitizenFeedback",
    "AIModelVersion",
    "AIAnalysisResult",
    "MLPrediction",
    "Badge",
    "UserBadge",
    "RewardTransaction",
    "LeaderboardSnapshot",
    "Notification",
    "NotificationPreference",
    "AuditLog",
    "SystemSetting",
]
