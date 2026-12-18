"""Gamification Engine with Anti-Abuse Safeguards, Dynamic Levels, Badges, and Reversal Support."""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.enums import CitizenLevel, NotificationType
from app.models.gamification import Badge, RewardTransaction, UserBadge
from app.models.system import Notification, SystemSetting
from app.models.user import UserProfile

DEFAULT_POINT_RULES: Dict[str, int] = {
    "VALID_REPORT": 25,
    "ACCURATE_VERIFICATION": 10,
    "SUPPORTING_EVIDENCE": 15,
    "COMMUNITY_PARTICIPATION": 5,
    "RESOLUTION_CONFIRMATION": 15,
}

LEVEL_THRESHOLDS = [
    (500, CitizenLevel.CIVIC_CHAMPION),
    (250, CitizenLevel.COMMUNITY_HERO),
    (120, CitizenLevel.CONTRIBUTOR),
    (40, CitizenLevel.EXPLORER),
    (0, CitizenLevel.BEGINNER),
]


def compute_level(points: int) -> CitizenLevel:
    for min_pts, lvl in LEVEL_THRESHOLDS:
        if points >= min_pts:
            return lvl
    return CitizenLevel.BEGINNER


def get_point_rules(db: Session) -> Dict[str, int]:
    import json

    setting = db.query(SystemSetting).filter(SystemSetting.key == "gamification_point_rules").first()
    if setting:
        try:
            loaded = json.loads(setting.value_json)
            return {**DEFAULT_POINT_RULES, **{k: int(v) for k, v in loaded.items()}}
        except Exception:
            pass
    return dict(DEFAULT_POINT_RULES)


def award_points(
    db: Session,
    user_id: str,
    action_type: str,
    reason: str,
    issue_id: Optional[str] = None,
    custom_points: Optional[int] = None,
    daily_cap: int = 120,
) -> Optional[RewardTransaction]:
    """Award points with anti-abuse duplicate and daily-cap checks."""
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        return None

    # Prevent awarding duplicate points for same user + issue + action
    if issue_id:
        existing = (
            db.query(RewardTransaction)
            .filter(
                RewardTransaction.user_id == user_id,
                RewardTransaction.issue_id == issue_id,
                RewardTransaction.action_type == action_type,
                RewardTransaction.is_reversed == False,
            )
            .first()
        )
        if existing:
            return None

    # Daily anti-farming cap
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    earned_today = (
        db.query(func.coalesce(func.sum(RewardTransaction.points_delta), 0))
        .filter(
            RewardTransaction.user_id == user_id,
            RewardTransaction.created_at >= since,
            RewardTransaction.is_reversed == False,
            RewardTransaction.points_delta > 0,
        )
        .scalar()
        or 0
    )
    if earned_today >= daily_cap:
        return None

    rules = get_point_rules(db)
    pts = custom_points if custom_points is not None else rules.get(action_type, 5)
    pts = min(pts, max(0, daily_cap - int(earned_today)))
    if pts <= 0:
        return None

    tx = RewardTransaction(
        user_id=user_id,
        issue_id=issue_id,
        action_type=action_type,
        points_delta=pts,
        reason=reason,
    )
    db.add(tx)
    profile.points += pts
    profile.level = compute_level(profile.points)
    db.flush()

    _check_and_award_badges(db, profile)
    return tx


def reverse_transaction(db: Session, transaction_id: str, admin_user_id: str, reason: str) -> RewardTransaction:
    """Reverse fraudulent or invalid reward points."""
    tx = db.query(RewardTransaction).filter(RewardTransaction.id == transaction_id).first()
    if not tx or tx.is_reversed:
        raise ValueError("Transaction not found or already reversed.")
    tx.is_reversed = True
    tx.reversed_by_id = admin_user_id

    profile = db.query(UserProfile).filter(UserProfile.user_id == tx.user_id).first()
    if profile:
        profile.points = max(0, profile.points - tx.points_delta)
        profile.level = compute_level(profile.points)

    reversal_tx = RewardTransaction(
        user_id=tx.user_id,
        issue_id=tx.issue_id,
        action_type="REVERSAL",
        points_delta=-tx.points_delta,
        reason=f"Reversed: {reason}",
        reversed_by_id=admin_user_id,
    )
    db.add(reversal_tx)
    db.flush()
    return reversal_tx


def _check_and_award_badges(db: Session, profile: UserProfile) -> List[Badge]:
    earned_badge_ids = {
        ub.badge_id
        for ub in db.query(UserBadge).filter(UserBadge.user_id == profile.user_id).all()
    }
    badges = db.query(Badge).filter(Badge.is_active == True).all()
    newly_awarded: List[Badge] = []

    for badge in badges:
        if badge.id in earned_badge_ids:
            continue
        unlocked = False
        if badge.criteria_type == "reports_submitted" and profile.reports_submitted >= badge.threshold:
            unlocked = True
        elif badge.criteria_type == "verifications_count" and profile.verifications_count >= badge.threshold:
            unlocked = True
        elif badge.criteria_type == "points" and profile.points >= badge.threshold:
            unlocked = True

        if unlocked:
            db.add(UserBadge(user_id=profile.user_id, badge_id=badge.id))
            profile.points += badge.points_bonus
            profile.level = compute_level(profile.points)
            db.add(
                Notification(
                    user_id=profile.user_id,
                    notification_type=NotificationType.ACHIEVEMENT,
                    title=f"Badge Unlocked: {badge.name}",
                    message=f"Congratulations! You earned '{badge.name}' (+{badge.points_bonus} bonus pts).",
                )
            )
            newly_awarded.append(badge)

    return newly_awarded
