"""Gamification, Leaderboards, and Notifications endpoints."""

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.database.session import get_db
from app.models.enums import RoleName
from app.models.gamification import Badge, RewardTransaction, UserBadge
from app.models.system import Notification, NotificationPreference
from app.models.user import User, UserProfile
from app.services.gamification import LEVEL_THRESHOLDS, reverse_transaction

gamification_router = APIRouter(prefix="/gamification", tags=["Gamification"])
leaderboard_router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])
notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationPrefsUpdate(BaseModel):
    in_app_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    sms_enabled: Optional[bool] = None
    whatsapp_enabled: Optional[bool] = None
    issue_updates: Optional[bool] = None
    community_activity: Optional[bool] = None
    achievements: Optional[bool] = None


@gamification_router.get("/me")
def get_my_gamification(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    profile = current_user.profile
    points = profile.points if profile else 0
    level = profile.level.value if profile else "Beginner"

    next_level = None
    points_to_next = 0
    for min_pts, lvl in sorted(LEVEL_THRESHOLDS, key=lambda x: x[0]):
        if min_pts > points:
            next_level = lvl.value
            points_to_next = min_pts - points
            break

    all_badges = db.query(Badge).filter(Badge.is_active == True).all()
    earned = {
        ub.badge_id: ub.awarded_at
        for ub in db.query(UserBadge).filter(UserBadge.user_id == current_user.id).all()
    }
    transactions = (
        db.query(RewardTransaction)
        .filter(RewardTransaction.user_id == current_user.id)
        .order_by(desc(RewardTransaction.created_at))
        .limit(30)
        .all()
    )

    return {
        "points": points,
        "level": level,
        "next_level": next_level,
        "points_to_next": points_to_next,
        "reports_submitted": profile.reports_submitted if profile else 0,
        "verifications_count": profile.verifications_count if profile else 0,
        "badges": [
            {
                "id": b.id,
                "code": b.code,
                "name": b.name,
                "description": b.description,
                "icon": b.icon,
                "color": b.color,
                "points_bonus": b.points_bonus,
                "earned": b.id in earned,
                "awarded_at": earned[b.id].isoformat() if b.id in earned else None,
            }
            for b in all_badges
        ],
        "recent_transactions": [
            {
                "id": t.id,
                "action_type": t.action_type,
                "points_delta": t.points_delta,
                "reason": t.reason,
                "is_reversed": t.is_reversed,
                "created_at": t.created_at.isoformat(),
            }
            for t in transactions
        ],
    }


@gamification_router.post("/reverse/{transaction_id}")
def reverse_reward_points(
    transaction_id: str,
    reason: str = Query(..., min_length=3),
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    try:
        reversal = reverse_transaction(db, transaction_id, admin.id, reason)
        db.commit()
        return {"message": "Points reversed.", "reversal_id": reversal.id, "points_delta": reversal.points_delta}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@leaderboard_router.get("")
def get_leaderboard(
    period: str = Query("all_time", pattern=r"^(weekly|monthly|all_time|area)$"),
    ward_area: Optional[str] = None,
    limit: int = Query(15, ge=1, le=50),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if period in {"weekly", "monthly"}:
        days = 7 if period == "weekly" else 30
        since = datetime.now(timezone.utc) - timedelta(days=days)
        rows = (
            db.query(
                User.id,
                User.username,
                UserProfile.full_name,
                UserProfile.ward_area,
                UserProfile.level,
                func.coalesce(func.sum(RewardTransaction.points_delta), 0).label("period_points"),
            )
            .join(UserProfile, User.id == UserProfile.user_id)
            .outerjoin(
                RewardTransaction,
                (RewardTransaction.user_id == User.id)
                & (RewardTransaction.created_at >= since)
                & (RewardTransaction.is_reversed == False),
            )
            .filter(User.is_active == True, User.role == RoleName.CITIZEN)
            .group_by(User.id, User.username, UserProfile.full_name, UserProfile.ward_area, UserProfile.level)
            .order_by(desc("period_points"))
            .limit(limit)
            .all()
        )
        entries = [
            {
                "rank": idx + 1,
                "user_id": r.id,
                "username": r.username,
                "full_name": r.full_name,
                "ward_area": r.ward_area,
                "level": r.level.value,
                "points": int(r.period_points),
            }
            for idx, r in enumerate(rows)
        ]
    else:
        q = (
            db.query(User, UserProfile)
            .join(UserProfile, User.id == UserProfile.user_id)
            .filter(User.is_active == True, User.role == RoleName.CITIZEN)
        )
        if period == "area" and ward_area:
            q = q.filter(UserProfile.ward_area.ilike(f"%{ward_area.strip()}%"))
        rows = q.order_by(desc(UserProfile.points)).limit(limit).all()
        entries = [
            {
                "rank": idx + 1,
                "user_id": u.id,
                "username": u.username,
                "full_name": p.full_name,
                "ward_area": p.ward_area,
                "level": p.level.value,
                "points": p.points,
                "reports_submitted": p.reports_submitted,
                "verifications_count": p.verifications_count,
            }
            for idx, (u, p) in enumerate(rows)
        ]

    return {"period": period, "ward_area": ward_area, "entries": entries}


@notifications_router.get("")
def list_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        q = q.filter(Notification.is_read == False)
    items = q.order_by(desc(Notification.created_at)).limit(50).all()
    unread_count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)
        .count()
    )
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": n.id,
                "issue_id": n.issue_id,
                "type": n.notification_type.value,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "channel_status": json.loads(n.channel_status_json) if n.channel_status_json else {},
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@notifications_router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    return {"id": notif.id, "is_read": True}


@notifications_router.post("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).update(
        {"is_read": True}
    )
    db.commit()
    return {"message": "All notifications marked as read."}


@notifications_router.get("/preferences")
def get_notification_preferences(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == current_user.id).first()
    if not pref:
        pref = NotificationPreference(user_id=current_user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return {
        "in_app_enabled": pref.in_app_enabled,
        "email_enabled": pref.email_enabled,
        "sms_enabled": pref.sms_enabled,
        "whatsapp_enabled": pref.whatsapp_enabled,
        "issue_updates": pref.issue_updates,
        "community_activity": pref.community_activity,
        "achievements": pref.achievements,
    }


@notifications_router.put("/preferences")
def update_notification_preferences(
    payload: NotificationPrefsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == current_user.id).first()
    if not pref:
        pref = NotificationPreference(user_id=current_user.id)
        db.add(pref)
    for field, val in payload.model_dump(exclude_none=True).items():
        setattr(pref, field, val)
    db.commit()
    return {"message": "Notification preferences updated."}
