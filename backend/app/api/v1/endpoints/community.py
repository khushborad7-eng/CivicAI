"""Community Verification (with Anti-Abuse Safeguards), Comments, Follow, and Support endpoints."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ai_models.duplicate_detection.engine import haversine_meters
from app.api.deps import get_current_user, require_roles
from app.core.rate_limit import rate_limiter
from app.core.security import sanitize_text
from app.database.session import get_db
from app.models.community import (
    CommunityVerification,
    IssueComment,
    IssueFollower,
    IssueSupport,
    VerificationHistory,
)
from app.models.enums import IssueStatus, NotificationType, RoleName, VerificationAction
from app.models.issue import Issue, IssueStatusHistory
from app.models.user import User
from app.schemas.community import CommentCreateIn, CommentOut, VerificationOut, VerificationSubmitIn
from app.services.gamification import award_points
from app.services.notifications import create_notification, log_audit, ws_manager

verification_router = APIRouter(prefix="/community/verification", tags=["Community Verification"])
comments_router = APIRouter(prefix="/community/comments", tags=["Community Comments"])
follow_router = APIRouter(prefix="/community/follow", tags=["Community Follow"])
support_router = APIRouter(prefix="/community/support", tags=["Community Support"])


def _recompute_verification_metrics(db: Session, issue: Issue) -> None:
    active = (
        db.query(CommunityVerification)
        .filter(CommunityVerification.issue_id == issue.id, CommunityVerification.is_active == True)
        .all()
    )
    confirm_actions = {
        VerificationAction.CONFIRM_EXISTS,
        VerificationAction.STILL_EXPERIENCING,
        VerificationAction.BECOME_WORSE,
    }
    confirms = [v for v in active if v.action in confirm_actions]
    flags = [v for v in active if v.action == VerificationAction.INACCURATE]

    issue.confirmations_count = len(confirms)
    issue.flags_count = len(flags)
    weighted_confirm = sum(v.weight for v in confirms)
    weighted_flag = sum(v.weight for v in flags)
    issue.verification_score = round(weighted_confirm - weighted_flag, 2)

    # Community votes support verification -> move to PENDING_REVIEW for human/moderator review when threshold reached
    if issue.status == IssueStatus.COMMUNITY_VERIFICATION and len(confirms) >= 2 and weighted_confirm >= 2.0:
        issue.status = IssueStatus.PENDING_REVIEW
        db.add(
            IssueStatusHistory(
                issue_id=issue.id,
                previous_status=IssueStatus.COMMUNITY_VERIFICATION,
                new_status=IssueStatus.PENDING_REVIEW,
                explanation=(
                    f"Reached {len(confirms)} community confirmations (score {issue.verification_score}). "
                    "Routed for moderator/admin verification review."
                ),
            )
        )


@verification_router.post("/{issue_id}", response_model=VerificationOut)
async def submit_verification(
    issue_id: str,
    payload: VerificationSubmitIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Rate limit verification actions per user
    rate_limiter.check(f"verify:{current_user.id}", 12, 60)

    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    if issue.reporter_id == current_user.id and current_user.role == RoleName.CITIZEN:
        raise HTTPException(status_code=400, detail="Reporters cannot verify their own submitted issue.")

    # Anti-abuse: detect burst suspicious voting on an issue
    recent_window = datetime.now(timezone.utc) - timedelta(minutes=2)
    burst_count = (
        db.query(VerificationHistory)
        .filter(VerificationHistory.issue_id == issue.id, VerificationHistory.created_at >= recent_window)
        .count()
    )
    suspicious_flag = burst_count >= 15

    distance_m = None
    weight = 1.0
    if payload.voter_latitude is not None and payload.voter_longitude is not None and issue.location:
        distance_m = haversine_meters(
            payload.voter_latitude,
            payload.voter_longitude,
            issue.location.latitude,
            issue.location.longitude,
        )
        weight = 1.25 if distance_m <= 1000 else 0.75

    existing = (
        db.query(CommunityVerification)
        .filter(CommunityVerification.issue_id == issue.id, CommunityVerification.user_id == current_user.id)
        .first()
    )

    if existing:
        if existing.action == payload.action and existing.comment == payload.comment:
            raise HTTPException(status_code=400, detail="You already have this active verification on the issue.")
        existing.action = payload.action
        existing.comment = sanitize_text(payload.comment) if payload.comment else None
        existing.evidence_url = payload.evidence_url
        existing.voter_latitude = payload.voter_latitude
        existing.voter_longitude = payload.voter_longitude
        existing.distance_meters = distance_m
        existing.weight = weight
        existing.is_disputed = suspicious_flag or payload.action == VerificationAction.INACCURATE
        verif = existing
    else:
        verif = CommunityVerification(
            issue_id=issue.id,
            user_id=current_user.id,
            action=payload.action,
            comment=sanitize_text(payload.comment) if payload.comment else None,
            evidence_url=payload.evidence_url,
            voter_latitude=payload.voter_latitude,
            voter_longitude=payload.voter_longitude,
            distance_meters=distance_m,
            weight=weight,
            is_disputed=suspicious_flag or payload.action == VerificationAction.INACCURATE,
        )
        db.add(verif)
        db.flush()
        if current_user.profile:
            current_user.profile.verifications_count += 1

    db.add(
        VerificationHistory(
            verification_id=verif.id,
            issue_id=issue.id,
            user_id=current_user.id,
            action=payload.action,
            note=verif.comment,
            suspicious_flag=suspicious_flag,
        )
    )

    _recompute_verification_metrics(db, issue)

    award_points(
        db,
        user_id=current_user.id,
        action_type="ACCURATE_VERIFICATION",
        reason=f"Verified issue {issue.reference_code} ({payload.action.value})",
        issue_id=issue.id,
    )
    create_notification(
        db,
        user_id=issue.reporter_id,
        notification_type=NotificationType.VERIFICATION_UPDATE,
        title=f"Verification Activity on {issue.reference_code}",
        message=f"Community member recorded: {payload.action.value.replace('_', ' ').title()}",
        issue_id=issue.id,
    )
    db.commit()
    db.refresh(verif)

    await ws_manager.broadcast(
        "issue_verified",
        {
            "issue_id": issue.id,
            "confirmations_count": issue.confirmations_count,
            "verification_score": issue.verification_score,
        },
    )

    return VerificationOut(
        id=verif.id,
        issue_id=verif.issue_id,
        user_id=verif.user_id,
        username=current_user.username,
        action=verif.action,
        comment=verif.comment,
        evidence_url=verif.evidence_url,
        distance_meters=verif.distance_meters,
        weight=verif.weight,
        is_disputed=verif.is_disputed,
        created_at=verif.created_at,
    )


@verification_router.get("/{issue_id}")
def get_issue_verifications(issue_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    items = (
        db.query(CommunityVerification)
        .filter(CommunityVerification.issue_id == issue_id, CommunityVerification.is_active == True)
        .order_by(desc(CommunityVerification.created_at))
        .all()
    )
    history = (
        db.query(VerificationHistory)
        .filter(VerificationHistory.issue_id == issue_id)
        .order_by(desc(VerificationHistory.created_at))
        .limit(30)
        .all()
    )
    users_map = {
        u.id: u.username
        for u in db.query(User).filter(User.id.in_([v.user_id for v in items] or ["_none_"])).all()
    }

    return {
        "issue_id": issue.id,
        "confirmations_count": issue.confirmations_count,
        "flags_count": issue.flags_count,
        "verification_score": issue.verification_score,
        "progress_percent": min(100, int((issue.confirmations_count / 3.0) * 100)),
        "verifications": [
            {
                "id": v.id,
                "user_id": v.user_id,
                "username": users_map.get(v.user_id, "citizen"),
                "action": v.action.value,
                "comment": v.comment,
                "distance_meters": v.distance_meters,
                "weight": v.weight,
                "is_disputed": v.is_disputed,
                "created_at": v.created_at.isoformat(),
            }
            for v in items
        ],
        "history": [
            {
                "id": h.id,
                "action": h.action.value,
                "note": h.note,
                "suspicious_flag": h.suspicious_flag,
                "created_at": h.created_at.isoformat(),
            }
            for h in history
        ],
    }


@comments_router.get("/{issue_id}", response_model=List[CommentOut])
def list_comments(issue_id: str, db: Session = Depends(get_db)):
    comments = (
        db.query(IssueComment)
        .filter(IssueComment.issue_id == issue_id, IssueComment.is_deleted == False, IssueComment.is_hidden == False)
        .order_by(IssueComment.created_at)
        .all()
    )
    user_ids = [c.user_id for c in comments] or ["_none_"]
    users = {u.id: u for u in db.query(User).filter(User.id.in_(user_ids)).all()}
    return [
        CommentOut(
            id=c.id,
            issue_id=c.issue_id,
            user_id=c.user_id,
            username=users[c.user_id].username if c.user_id in users else "citizen",
            role=users[c.user_id].role.value if c.user_id in users else "CITIZEN",
            content=c.content,
            is_moderator_announcement=c.is_moderator_announcement,
            is_flagged=c.is_flagged,
            created_at=c.created_at,
        )
        for c in comments
    ]


@comments_router.post("/{issue_id}", response_model=CommentOut)
def create_comment(
    issue_id: str,
    payload: CommentCreateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rate_limiter.check(f"comment:{current_user.id}", 20, 60)
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    is_mod_ann = bool(
        payload.is_moderator_announcement
        and current_user.role in {RoleName.COMMUNITY_MODERATOR, RoleName.ADMINISTRATOR}
    )
    comment = IssueComment(
        issue_id=issue.id,
        user_id=current_user.id,
        parent_comment_id=payload.parent_comment_id,
        content=sanitize_text(payload.content),
        is_moderator_announcement=is_mod_ann,
    )
    db.add(comment)
    award_points(
        db,
        user_id=current_user.id,
        action_type="COMMUNITY_PARTICIPATION",
        reason=f"Contributed to discussion on {issue.reference_code}",
        issue_id=issue.id,
    )
    if issue.reporter_id != current_user.id:
        create_notification(
            db,
            user_id=issue.reporter_id,
            notification_type=NotificationType.COMMENT,
            title=f"New Comment on {issue.reference_code}",
            message=f"{current_user.username}: {comment.content[:100]}",
            issue_id=issue.id,
        )
    db.commit()
    db.refresh(comment)
    return CommentOut(
        id=comment.id,
        issue_id=comment.issue_id,
        user_id=comment.user_id,
        username=current_user.username,
        role=current_user.role.value,
        content=comment.content,
        is_moderator_announcement=comment.is_moderator_announcement,
        is_flagged=comment.is_flagged,
        created_at=comment.created_at,
    )


@comments_router.post("/{comment_id}/flag")
def flag_comment(
    comment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = db.query(IssueComment).filter(IssueComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found.")
    comment.is_flagged = True
    log_audit(db, current_user.id, "COMMENT_FLAGGED", "comment", comment.id)
    db.commit()
    return {"message": "Comment flagged for moderator review."}


@comments_router.post("/{comment_id}/moderate")
def moderate_comment(
    comment_id: str,
    hide: bool = Query(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.COMMUNITY_MODERATOR, RoleName.ADMINISTRATOR)),
):
    comment = db.query(IssueComment).filter(IssueComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found.")
    comment.is_hidden = hide
    comment.is_flagged = False
    log_audit(db, current_user.id, "COMMENT_MODERATED", "comment", comment.id, {"hidden": hide})
    db.commit()
    return {"comment_id": comment.id, "is_hidden": comment.is_hidden}


@follow_router.post("/{issue_id}")
def toggle_follow(
    issue_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")
    existing = (
        db.query(IssueFollower)
        .filter(IssueFollower.issue_id == issue_id, IssueFollower.user_id == current_user.id)
        .first()
    )
    if existing:
        db.delete(existing)
        issue.followers_count = max(0, issue.followers_count - 1)
        following = False
    else:
        db.add(IssueFollower(issue_id=issue_id, user_id=current_user.id))
        issue.followers_count += 1
        following = True
    db.commit()
    return {"following": following, "followers_count": issue.followers_count}


@support_router.post("/{issue_id}")
def toggle_support(
    issue_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")
    existing = (
        db.query(IssueSupport)
        .filter(IssueSupport.issue_id == issue_id, IssueSupport.user_id == current_user.id)
        .first()
    )
    if existing:
        db.delete(existing)
        issue.support_count = max(0, issue.support_count - 1)
        supported = False
    else:
        db.add(IssueSupport(issue_id=issue_id, user_id=current_user.id))
        issue.support_count += 1
        supported = True
    db.commit()
    return {"supported": supported, "support_count": issue.support_count}
