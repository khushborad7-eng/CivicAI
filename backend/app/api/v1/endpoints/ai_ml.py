"""AI Vision, Video, NLP, Generative AI, Chatbot, and ML Prediction endpoints."""

import json
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ai_models.duplicate_detection.engine import haversine_meters
from ai_models.training.train_models import train_and_evaluate
from app.ai.llm_service import llm_service
from app.ai.service import get_image_detector, get_nlp_analyzer, get_video_processor
from app.api.deps import get_current_user, get_current_user_optional, require_roles
from app.database.session import get_db
from app.ml.service import get_predictive_engine
from app.models.enums import IssueStatus, RoleName
from app.models.issue import Issue
from app.models.user import User
from app.schemas.community import (
    AdminAIQuestionIn,
    CommunityChatIn,
    GenerativeReportAssistIn,
    NLPAnalyzeIn,
    PriorityPredictIn,
)
from app.services.storage import storage_service

ai_image_router = APIRouter(prefix="/ai/image", tags=["AI Computer Vision"])
ai_video_router = APIRouter(prefix="/ai/video", tags=["AI Video Analysis"])
ai_nlp_router = APIRouter(prefix="/ai/nlp", tags=["AI NLP"])
ai_gen_router = APIRouter(prefix="/ai/generative", tags=["Generative AI"])
ai_chat_router = APIRouter(prefix="/ai/chat", tags=["Community AI Chat"])
ml_router = APIRouter(prefix="/ml/predictions", tags=["ML Predictions"])


@ai_image_router.post("/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    file_name, file_path, public_url, size_bytes = await storage_service.save_upload(file, "image")
    annotated_name = f"ann_{Path(file_name).stem}.jpg"
    annotated_dest = str(Path(file_path).parent / annotated_name)
    result = get_image_detector().detect(file_path, annotated_output_path=annotated_dest)
    out = result.to_dict()
    out["uploaded_url"] = public_url
    out["annotated_url"] = f"/uploads/images/{annotated_name}" if result.annotated_path else None
    out["file_size_bytes"] = size_bytes
    return out


@ai_video_router.post("/analyze")
async def analyze_video(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    file_name, file_path, public_url, size_bytes = await storage_service.save_upload(file, "video")
    result = get_video_processor().analyze(file_path)
    out = result.to_dict()
    out["uploaded_url"] = public_url
    out["file_size_bytes"] = size_bytes
    return out


@ai_nlp_router.post("/analyze")
def analyze_text(
    payload: NLPAnalyzeIn,
    _user: User = Depends(get_current_user_optional),
) -> Dict[str, Any]:
    res = get_nlp_analyzer().analyze(payload.text, language_hint=payload.language)
    return res.to_dict()


@ai_gen_router.post("/report-assist")
def generative_report_assist(
    payload: GenerativeReportAssistIn,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return llm_service.assist_report(current_user.id, payload.title, payload.description, payload.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@ai_gen_router.post("/resolution-assist/{issue_id}")
def generative_resolution_assist(
    issue_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleName.DEPARTMENT_STAFF, RoleName.COMMUNITY_MODERATOR, RoleName.ADMINISTRATOR)
    ),
) -> Dict[str, Any]:
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")
    context = {
        "title": issue.title,
        "category": issue.category.name if issue.category else "General",
        "department": issue.assigned_department.name if issue.assigned_department else None,
        "priority": issue.priority.value,
        "confirmations_count": issue.confirmations_count,
        "history": [h.new_status.value for h in issue.status_history],
    }
    try:
        return llm_service.assist_resolution(current_user.id, context, issue.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@ai_gen_router.post("/admin-insights")
def generative_admin_insights(
    payload: AdminAIQuestionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.ADMINISTRATOR, RoleName.COMMUNITY_MODERATOR)),
) -> Dict[str, Any]:
    issues = db.query(Issue).filter(Issue.is_deleted == False).all()
    cat_counts: Dict[str, int] = {}
    pts: List[Dict[str, Any]] = []
    for i in issues:
        cname = i.category.name if i.category else "Other"
        cat_counts[cname] = cat_counts.get(cname, 0) + 1
        if i.location:
            pts.append(
                {
                    "latitude": i.location.latitude,
                    "longitude": i.location.longitude,
                    "category": cname,
                    "ward_area": i.location.ward_area,
                }
            )
    top_cats = [{"name": k, "count": v} for k, v in sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)]
    hotspots = get_predictive_engine().detect_hotspots(pts)
    analytics_ctx = {
        "total_issues": len(issues),
        "resolved_issues": sum(1 for i in issues if i.status in {IssueStatus.RESOLVED, IssueStatus.CLOSED}),
        "pending_issues": sum(1 for i in issues if i.status not in {IssueStatus.RESOLVED, IssueStatus.CLOSED, IssueStatus.REJECTED}),
        "top_categories": top_cats,
        "hotspots": hotspots[:3],
    }
    try:
        return llm_service.admin_insights(current_user.id, payload.question, analytics_ctx)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@ai_chat_router.post("")
def community_ai_chat(
    payload: CommunityChatIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
) -> Dict[str, Any]:
    user_key = current_user.id if current_user else "anonymous"
    public_issues = (
        db.query(Issue)
        .filter(Issue.is_deleted == False, Issue.is_public == True)
        .order_by(desc(Issue.created_at))
        .limit(40)
        .all()
    )
    if payload.latitude is not None and payload.longitude is not None:
        public_issues = [
            i
            for i in public_issues
            if i.location and haversine_meters(payload.latitude, payload.longitude, i.location.latitude, i.location.longitude) <= 3000
        ]

    nearby_serialized = [
        {
            "id": i.id,
            "reference_code": i.reference_code,
            "title": i.title,
            "status": i.status.value,
            "priority": i.priority.value,
            "category": i.category.name if i.category else "General",
            "ward_area": i.location.ward_area if i.location else None,
        }
        for i in public_issues[:8]
    ]
    all_issues = db.query(Issue).filter(Issue.is_deleted == False, Issue.is_public == True).all()
    stats = {
        "total_issues": len(all_issues),
        "verified_issues": sum(
            1 for i in all_issues if i.status in {IssueStatus.VERIFIED, IssueStatus.ASSIGNED, IssueStatus.IN_PROGRESS, IssueStatus.RESOLVED, IssueStatus.CLOSED}
        ),
        "resolved_issues": sum(1 for i in all_issues if i.status in {IssueStatus.RESOLVED, IssueStatus.CLOSED}),
    }
    try:
        return llm_service.community_chat(
            user_key=user_key,
            message=payload.message,
            language=payload.language,
            authorized_context={"nearby_issues": nearby_serialized, "platform_stats": stats},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@ml_router.post("/priority")
def predict_issue_priority(payload: PriorityPredictIn) -> Dict[str, Any]:
    eng = get_predictive_engine()
    prio = eng.predict_priority(**payload.model_dump())
    eta = eng.estimate_resolution_time(**payload.model_dump())
    return {"priority_prediction": prio, "resolution_time_estimate": eta}


@ml_router.get("/insights")
def get_predictive_insights(db: Session = Depends(get_db)) -> Dict[str, Any]:
    issues = db.query(Issue).filter(Issue.is_deleted == False).all()
    points: List[Dict[str, Any]] = []
    records: List[Dict[str, Any]] = []
    for i in issues:
        cname = i.category.name if i.category else "Other"
        ward = i.location.ward_area if i.location else "General"
        if i.location:
            points.append(
                {
                    "id": i.id,
                    "latitude": i.location.latitude,
                    "longitude": i.location.longitude,
                    "category": cname,
                    "ward_area": ward,
                }
            )
        records.append(
            {
                "id": i.id,
                "category": cname,
                "ward_area": ward,
                "status": i.status.value,
                "created_at": i.created_at,
            }
        )

    eng = get_predictive_engine()
    return {
        "hotspots": eng.detect_hotspots(points),
        "recurring_areas": eng.predict_recurring_areas(records),
        "trend_forecasts": eng.forecast_trends(records),
        "model_metrics": eng.metrics,
    }


@ml_router.post("/retrain")
def retrain_ml_models(
    _admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
) -> Dict[str, Any]:
    eng = get_predictive_engine()
    metrics = train_and_evaluate(eng.artifacts_dir)
    eng._ensure_models_loaded()
    return {"message": "ML models retrained and evaluated.", "metrics": metrics}
