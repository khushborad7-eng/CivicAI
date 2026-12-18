"""Issue Lifecycle, Media Upload + CV Analysis, Duplicate Detection, and Citizen Feedback endpoints."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ai_models.duplicate_detection.engine import CandidateIssue, haversine_meters
from app.ai.service import get_duplicate_engine, get_image_detector, get_nlp_analyzer, get_video_processor
from app.api.deps import get_current_user, get_current_user_optional, require_roles
from app.core.security import sanitize_text
from app.database.session import get_db
from app.ml.service import get_predictive_engine
from app.models.ai_ml import AIAnalysisResult, MLPrediction
from app.models.community import CitizenFeedback
from app.models.enums import IssuePriority, IssueStatus, MediaType, NotificationType, RoleName
from app.models.issue import (
    Issue,
    IssueCategory,
    IssueLocation,
    IssueMedia,
    IssueStatusHistory,
)
from app.models.user import Department, User
from app.schemas.community import CitizenFeedbackIn, DuplicateCheckIn
from app.schemas.issue import (
    IssueCreate,
    IssueDetailOut,
    IssueMediaOut,
    IssueStatusUpdateIn,
    IssueSummaryOut,
    PaginatedIssuesOut,
)
from app.services.gamification import award_points
from app.services.notifications import create_notification, log_audit, ws_manager
from app.services.storage import storage_service

issues_router = APIRouter(prefix="/issues", tags=["Issues"])
media_router = APIRouter(prefix="/issues/media", tags=["Issue Media"])


def _serialize_issue_summary(issue: Issue) -> IssueSummaryOut:
    return IssueSummaryOut(
        id=issue.id,
        reference_code=issue.reference_code,
        title=issue.title,
        description=issue.description,
        status=issue.status,
        priority=issue.priority,
        category_id=issue.category_id,
        category_name=issue.category.name if issue.category else None,
        assigned_department_id=issue.assigned_department_id,
        assigned_department_name=issue.assigned_department.name if issue.assigned_department else None,
        reporter_username=issue.reporter.username if issue.reporter else None,
        confirmations_count=issue.confirmations_count,
        flags_count=issue.flags_count,
        followers_count=issue.followers_count,
        support_count=issue.support_count,
        verification_score=issue.verification_score,
        ai_suggested_category=issue.ai_suggested_category,
        ai_summary=issue.ai_summary,
        location=issue.location,
        media=issue.media,
        created_at=issue.created_at,
        updated_at=issue.updated_at,
        resolved_at=issue.resolved_at,
    )


def _generate_ref_code() -> str:
    return f"CIV-{datetime.now(timezone.utc).strftime('%y%m')}-{uuid.uuid4().hex[:6].upper()}"


@issues_router.post("/duplicate-check")
def check_potential_duplicates(
    payload: DuplicateCheckIn,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    rows = (
        db.query(Issue)
        .join(IssueLocation, Issue.id == IssueLocation.issue_id)
        .filter(
            Issue.is_deleted == False,
            Issue.status != IssueStatus.REJECTED,
            Issue.status != IssueStatus.DUPLICATE_LINKED,
        )
        .all()
    )
    candidates = [
        CandidateIssue(
            id=i.id,
            reference_code=i.reference_code,
            title=i.title,
            description=i.description,
            category_id=i.category_id,
            category_name=i.category.name if i.category else "General",
            status=i.status.value,
            latitude=i.location.latitude,
            longitude=i.location.longitude,
            created_at=i.created_at,
        )
        for i in rows
        if i.location
    ]
    matches = get_duplicate_engine().find_duplicates(
        title=sanitize_text(payload.title),
        description=sanitize_text(payload.description),
        category_id=payload.category_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        candidates=candidates,
        max_distance_meters=payload.max_distance_meters,
    )
    return {"matches": [m.to_dict() for m in matches], "count": len(matches)}


@issues_router.post("", response_model=IssueDetailOut, status_code=status.HTTP_201_CREATED)
async def create_issue(
    payload: IssueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category = db.query(IssueCategory).filter(IssueCategory.id == payload.category_id, IssueCategory.is_active == True).first()
    if not category:
        raise HTTPException(status_code=404, detail="Selected issue category not found.")

    clean_title = sanitize_text(payload.title)
    clean_desc = sanitize_text(payload.description)

    # 1. Run NLP Analysis
    nlp_out = get_nlp_analyzer().analyze(f"{clean_title}. {clean_desc}", language_hint=payload.language)
    sev_map = {"LOW": 0.3, "MEDIUM": 0.58, "HIGH": 0.85, "CRITICAL": 0.95}
    sev_score = sev_map.get(nlp_out.suggested_severity, 0.55)

    # 2. Run ML Priority & ETA prediction
    ml_engine = get_predictive_engine()
    prio_pred = ml_engine.predict_priority(
        category_name=category.name,
        severity_score=sev_score,
        ai_confidence=nlp_out.confidence,
        description_urgency=abs(nlp_out.sentiment_score),
    )
    eta_pred = ml_engine.estimate_resolution_time(
        category_name=category.name,
        severity_score=sev_score,
        ai_confidence=nlp_out.confidence,
    )

    chosen_priority = payload.priority or IssuePriority(prio_pred["suggested_priority"])

    issue = Issue(
        reference_code=_generate_ref_code(),
        title=clean_title,
        description=clean_desc,
        language=nlp_out.language,
        reporter_id=current_user.id,
        category_id=category.id,
        assigned_department_id=category.default_department_id,
        status=IssueStatus.COMMUNITY_VERIFICATION,
        priority=chosen_priority,
        severity_score=sev_score,
        affected_area_info=sanitize_text(payload.affected_area_info) if payload.affected_area_info else None,
        ai_suggested_category=nlp_out.category,
        ai_summary=nlp_out.summary,
        ai_keywords_json=json.dumps(nlp_out.keywords),
    )
    db.add(issue)
    db.flush()

    wkt_point = f"POINT({payload.location.longitude} {payload.location.latitude})"
    loc = IssueLocation(
        issue_id=issue.id,
        latitude=payload.location.latitude,
        longitude=payload.location.longitude,
        address=sanitize_text(payload.location.address),
        ward_area=sanitize_text(payload.location.ward_area) if payload.location.ward_area else None,
        city=sanitize_text(payload.location.city),
        postal_code=sanitize_text(payload.location.postal_code) if payload.location.postal_code else None,
        geom=wkt_point,
    )
    db.add(loc)

    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=None,
            new_status=IssueStatus.SUBMITTED,
            updated_by_id=current_user.id,
            explanation="Citizen submitted civic issue report.",
        )
    )
    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=IssueStatus.SUBMITTED,
            new_status=IssueStatus.COMMUNITY_VERIFICATION,
            updated_by_id=current_user.id,
            explanation=f"AI NLP triage completed ({nlp_out.category}). Open for nearby community verification.",
        )
    )

    db.add(
        AIAnalysisResult(
            issue_id=issue.id,
            analysis_type="nlp",
            is_demo_fallback=False,
            confidence_score=nlp_out.confidence,
            raw_output_json=json.dumps(nlp_out.to_dict()),
            summary=nlp_out.summary,
        )
    )
    db.add(
        MLPrediction(
            issue_id=issue.id,
            prediction_type="priority",
            predicted_label=prio_pred["suggested_priority"],
            confidence=prio_pred["confidence"],
            factors_json=json.dumps(prio_pred["contributing_factors"]),
        )
    )
    db.add(
        MLPrediction(
            issue_id=issue.id,
            prediction_type="resolution_time",
            predicted_value=eta_pred["estimated_hours"],
            uncertainty_range=eta_pred["uncertainty_label"],
            disclaimer=eta_pred["disclaimer"],
        )
    )

    if current_user.profile:
        current_user.profile.reports_submitted += 1
    award_points(
        db,
        user_id=current_user.id,
        action_type="VALID_REPORT",
        reason=f"Submitted civic report {issue.reference_code}",
        issue_id=issue.id,
    )
    create_notification(
        db,
        user_id=current_user.id,
        notification_type=NotificationType.ISSUE_CREATED,
        title=f"Report Submitted: {issue.reference_code}",
        message=f"Your issue '{issue.title}' is live for community verification.",
        issue_id=issue.id,
    )
    log_audit(db, current_user.id, "ISSUE_CREATED", "issue", issue.id, {"ref": issue.reference_code})
    db.commit()
    db.refresh(issue)

    await ws_manager.broadcast("issue_created", {"id": issue.id, "reference_code": issue.reference_code, "title": issue.title})
    return get_issue_detail(issue.id, db, current_user)


@issues_router.get("", response_model=PaginatedIssuesOut)
def list_issues(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    search: Optional[str] = None,
    category_id: Optional[str] = None,
    status_filter: Optional[IssueStatus] = Query(default=None, alias="status"),
    priority: Optional[IssuePriority] = None,
    ward_area: Optional[str] = None,
    mine: bool = False,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius_meters: Optional[float] = Query(default=None, ge=50, le=50000),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    query = db.query(Issue).filter(Issue.is_deleted == False)
    if mine:
        if not current_user:
            raise HTTPException(status_code=401, detail="Login required to filter personal reports.")
        query = query.filter(Issue.reporter_id == current_user.id)
    elif not current_user or current_user.role == RoleName.CITIZEN:
        query = query.filter(Issue.is_public == True)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Issue.title.ilike(term)) | (Issue.description.ilike(term)) | (Issue.reference_code.ilike(term))
        )
    if category_id:
        query = query.filter(Issue.category_id == category_id)
    if status_filter:
        query = query.filter(Issue.status == status_filter)
    if priority:
        query = query.filter(Issue.priority == priority)
    if ward_area:
        query = query.join(IssueLocation, Issue.id == IssueLocation.issue_id).filter(
            IssueLocation.ward_area.ilike(f"%{ward_area.strip()}%")
        )

    rows = query.order_by(desc(Issue.created_at)).all()

    if lat is not None and lng is not None and radius_meters is not None:
        rows = [
            i
            for i in rows
            if i.location and haversine_meters(lat, lng, i.location.latitude, i.location.longitude) <= radius_meters
        ]

    total = len(rows)
    start = (page - 1) * page_size
    page_items = rows[start : start + page_size]

    return PaginatedIssuesOut(
        items=[_serialize_issue_summary(i) for i in page_items],
        total=total,
        page=page,
        page_size=page_size,
    )


@issues_router.get("/{issue_id}", response_model=IssueDetailOut)
def get_issue_detail(
    issue_id: str,
    db: Session = Depends(get_db),
    _user: Optional[User] = Depends(get_current_user_optional),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    keywords: List[str] = []
    if issue.ai_keywords_json:
        try:
            keywords = json.loads(issue.ai_keywords_json)
        except Exception:
            keywords = []

    summary = _serialize_issue_summary(issue)
    return IssueDetailOut(
        **summary.model_dump(),
        language=issue.language,
        severity_score=issue.severity_score,
        affected_area_info=issue.affected_area_info,
        ai_keywords=keywords,
        status_history=issue.status_history,
        assignments=[
            {
                "id": a.id,
                "department_id": a.department_id,
                "staff_user_id": a.staff_user_id,
                "work_instructions": a.work_instructions,
                "progress_notes": a.progress_notes,
                "completion_summary": a.completion_summary,
                "resolution_approved": a.resolution_approved,
                "assigned_at": a.assigned_at.isoformat(),
                "completed_at": a.completed_at.isoformat() if a.completed_at else None,
            }
            for a in issue.assignments
        ],
        ai_results=[
            {
                "id": r.id,
                "analysis_type": r.analysis_type,
                "is_demo_fallback": r.is_demo_fallback,
                "confidence_score": r.confidence_score,
                "summary": r.summary,
                "raw_output": json.loads(r.raw_output_json),
                "created_at": r.created_at.isoformat(),
            }
            for r in issue.ai_results
        ],
        ml_predictions=[
            {
                "id": p.id,
                "prediction_type": p.prediction_type,
                "predicted_label": p.predicted_label,
                "predicted_value": p.predicted_value,
                "uncertainty_range": p.uncertainty_range,
                "confidence": p.confidence,
                "factors": json.loads(p.factors_json) if p.factors_json else [],
                "disclaimer": p.disclaimer,
            }
            for p in issue.ml_predictions
        ],
    )


@issues_router.patch("/{issue_id}/status")
async def update_issue_status(
    issue_id: str,
    payload: IssueStatusUpdateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.ADMINISTRATOR, RoleName.COMMUNITY_MODERATOR, RoleName.DEPARTMENT_STAFF)
    ),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    if payload.new_status == IssueStatus.RESOLVED and current_user.role == RoleName.DEPARTMENT_STAFF:
        has_evidence = any(
            m.media_type in {MediaType.AFTER_IMAGE, MediaType.EVIDENCE_IMAGE} for m in issue.media
        )
        if not has_evidence and not payload.evidence_url:
            raise HTTPException(
                status_code=400,
                detail="Resolution evidence (after photograph or evidence URL) is required before marking resolved.",
            )

    prev_status = issue.status
    issue.status = payload.new_status
    if payload.new_status == IssueStatus.RESOLVED:
        issue.resolved_at = datetime.now(timezone.utc)

    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=prev_status,
            new_status=payload.new_status,
            updated_by_id=current_user.id,
            explanation=sanitize_text(payload.explanation) if payload.explanation else None,
            evidence_url=payload.evidence_url,
        )
    )
    create_notification(
        db,
        user_id=issue.reporter_id,
        notification_type=NotificationType.STATUS_CHANGE,
        title=f"Issue {issue.reference_code} Updated: {payload.new_status.value}",
        message=payload.explanation or f"Status changed from {prev_status.value} to {payload.new_status.value}.",
        issue_id=issue.id,
    )
    log_audit(
        db,
        current_user.id,
        "ISSUE_STATUS_UPDATED",
        "issue",
        issue.id,
        {"from": prev_status.value, "to": payload.new_status.value},
    )
    db.commit()

    await ws_manager.broadcast(
        "issue_status_changed",
        {"issue_id": issue.id, "reference_code": issue.reference_code, "new_status": payload.new_status.value},
    )
    return {"issue_id": issue.id, "previous_status": prev_status.value, "new_status": payload.new_status.value}


@issues_router.post("/{issue_id}/feedback")
def submit_resolution_feedback(
    issue_id: str,
    payload: CitizenFeedbackIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    fb = CitizenFeedback(
        issue_id=issue.id,
        user_id=current_user.id,
        rating=payload.rating,
        is_actually_resolved=payload.is_actually_resolved,
        request_reopen=payload.request_reopen,
        comments=sanitize_text(payload.comments) if payload.comments else None,
    )
    db.add(fb)

    if payload.request_reopen and issue.status in {IssueStatus.RESOLVED, IssueStatus.CLOSED}:
        prev = issue.status
        issue.status = IssueStatus.REOPENED
        db.add(
            IssueStatusHistory(
                issue_id=issue.id,
                previous_status=prev,
                new_status=IssueStatus.REOPENED,
                updated_by_id=current_user.id,
                explanation=f"Citizen requested reopening: {fb.comments or 'Issue still persists'}",
            )
        )
    elif payload.is_actually_resolved:
        award_points(
            db,
            user_id=current_user.id,
            action_type="RESOLUTION_CONFIRMATION",
            reason=f"Confirmed resolution on {issue.reference_code}",
            issue_id=issue.id,
        )

    db.commit()
    return {"message": "Feedback recorded.", "issue_status": issue.status.value}


@media_router.post("/{issue_id}/upload", response_model=IssueMediaOut)
async def upload_issue_media(
    issue_id: str,
    media_type: MediaType = Form(MediaType.IMAGE),
    run_ai: bool = Form(True),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    kind = "video" if media_type == MediaType.VIDEO else "image"
    file_name, file_path, public_url, size_bytes = await storage_service.save_upload(file, kind)

    annotated_url = None
    if run_ai and kind == "image":
        annotated_name = f"ann_{Path(file_name).stem}.jpg"
        annotated_dest = str(Path(file_path).parent / annotated_name)
        det = get_image_detector().detect(file_path, annotated_output_path=annotated_dest)
        if det.annotated_path:
            annotated_url = f"/uploads/images/{annotated_name}"
        db.add(
            AIAnalysisResult(
                issue_id=issue.id,
                analysis_type="image_cv",
                is_demo_fallback=det.is_demo_fallback,
                confidence_score=det.top_confidence,
                detected_classes_json=json.dumps([d.label for d in det.detections]),
                raw_output_json=json.dumps(det.to_dict()),
                summary=det.mode_notice,
            )
        )
    elif run_ai and kind == "video":
        vid_res = get_video_processor().analyze(file_path)
        db.add(
            AIAnalysisResult(
                issue_id=issue.id,
                analysis_type="video_cv",
                is_demo_fallback=vid_res.is_demo_fallback,
                confidence_score=vid_res.max_confidence,
                detected_classes_json=json.dumps(list(vid_res.aggregated_classes.keys())),
                raw_output_json=json.dumps(vid_res.to_dict()),
                summary=vid_res.summary,
            )
        )

    media = IssueMedia(
        issue_id=issue.id,
        uploaded_by_id=current_user.id,
        media_type=media_type,
        file_name=file_name,
        file_path=file_path,
        public_url=public_url,
        annotated_url=annotated_url,
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=size_bytes,
    )
    db.add(media)
    if media_type == MediaType.EVIDENCE_IMAGE:
        award_points(
            db,
            user_id=current_user.id,
            action_type="SUPPORTING_EVIDENCE",
            reason=f"Added supporting evidence photo for {issue.reference_code}",
            issue_id=issue.id,
        )
    db.commit()
    db.refresh(media)
    return media
