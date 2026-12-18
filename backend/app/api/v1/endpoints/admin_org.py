"""Categories, Departments, Staff Portal, Issue Assignments, Moderator & Admin Management endpoints."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import settings
from app.core.security import sanitize_text
from app.database.session import get_db
from app.models.community import CommunityVerification, IssueComment, VerificationHistory
from app.models.enums import (
    IssuePriority,
    IssueStatus,
    MediaType,
    NotificationType,
    RelationshipType,
    RoleName,
)
from app.models.issue import (
    Issue,
    IssueAssignment,
    IssueCategory,
    IssueRelationship,
    IssueStatusHistory,
)
from app.models.system import AuditLog, SystemSetting
from app.models.user import Department, Moderator, StaffProfile, User, UserRole
from app.schemas.community import DuplicateLinkIn
from app.schemas.issue import IssueAssignIn, StaffProgressUpdateIn
from app.services.notifications import create_notification, log_audit, ws_manager

categories_router = APIRouter(prefix="/categories", tags=["Categories"])
departments_router = APIRouter(prefix="/departments", tags=["Departments"])
staff_router = APIRouter(prefix="/staff", tags=["Department Staff"])
assignments_router = APIRouter(prefix="/assignments", tags=["Assignments"])
admin_router = APIRouter(prefix="/admin", tags=["Admin & Moderation"])


class CategoryCreateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    slug: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    icon: str = "AlertCircle"
    color: str = "#2563EB"
    default_department_id: Optional[str] = None
    default_priority: IssuePriority = IssuePriority.MEDIUM


class DepartmentCreateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    code: str = Field(..., min_length=2, max_length=40)
    description: Optional[str] = None
    contact_email: Optional[str] = None
    sla_hours: int = Field(default=72, ge=4, le=720)


class UserRoleUpdateIn(BaseModel):
    role: RoleName
    is_active: Optional[bool] = None
    department_id: Optional[str] = None


class SystemSettingUpdateIn(BaseModel):
    key: str
    value: Any
    description: Optional[str] = None


@categories_router.get("")
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(IssueCategory).filter(IssueCategory.is_active == True).order_by(IssueCategory.name).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "slug": c.slug,
            "description": c.description,
            "icon": c.icon,
            "color": c.color,
            "default_department_id": c.default_department_id,
            "default_priority": c.default_priority.value,
        }
        for c in cats
    ]


@categories_router.post("", status_code=201)
def create_category(
    payload: CategoryCreateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    if db.query(IssueCategory).filter(IssueCategory.slug == payload.slug).first():
        raise HTTPException(status_code=400, detail="Category slug already exists.")
    cat = IssueCategory(
        name=sanitize_text(payload.name),
        slug=sanitize_text(payload.slug),
        description=sanitize_text(payload.description) if payload.description else None,
        icon=payload.icon,
        color=payload.color,
        default_department_id=payload.default_department_id,
        default_priority=payload.default_priority,
    )
    db.add(cat)
    log_audit(db, admin.id, "CATEGORY_CREATED", "category", cat.id, {"name": cat.name})
    db.commit()
    db.refresh(cat)
    return {"id": cat.id, "name": cat.name, "slug": cat.slug}


@departments_router.get("")
def list_departments(db: Session = Depends(get_db)):
    depts = db.query(Department).filter(Department.is_active == True).order_by(Department.name).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "description": d.description,
            "contact_email": d.contact_email,
            "sla_hours": d.sla_hours,
        }
        for d in depts
    ]


@departments_router.post("", status_code=201)
def create_department(
    payload: DepartmentCreateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    if db.query(Department).filter(Department.code == payload.code).first():
        raise HTTPException(status_code=400, detail="Department code already exists.")
    dept = Department(
        name=sanitize_text(payload.name),
        code=sanitize_text(payload.code),
        description=sanitize_text(payload.description) if payload.description else None,
        contact_email=payload.contact_email,
        sla_hours=payload.sla_hours,
    )
    db.add(dept)
    log_audit(db, admin.id, "DEPARTMENT_CREATED", "department", dept.id, {"name": dept.name})
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "name": dept.name, "code": dept.code}


@staff_router.get("")
def list_staff(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles(RoleName.ADMINISTRATOR, RoleName.COMMUNITY_MODERATOR)),
):
    rows = db.query(StaffProfile).all()
    out = []
    for sp in rows:
        u = sp.user
        out.append(
            {
                "id": sp.id,
                "user_id": sp.user_id,
                "username": u.username if u else "",
                "full_name": u.profile.full_name if u and u.profile else "",
                "department_id": sp.department_id,
                "department_name": sp.department.name if sp.department else "",
                "employee_code": sp.employee_code,
                "designation": sp.designation,
                "service_zone": sp.service_zone,
                "is_available": sp.is_available,
                "completed_tasks": sp.completed_tasks,
            }
        )
    return out


@staff_router.get("/assigned-issues")
def get_staff_assigned_issues(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.DEPARTMENT_STAFF, RoleName.ADMINISTRATOR)),
):
    q = db.query(Issue).filter(Issue.is_deleted == False)
    if current_user.role == RoleName.DEPARTMENT_STAFF:
        dept_id = current_user.staff_profile.department_id if current_user.staff_profile else None
        assignments = (
            db.query(IssueAssignment)
            .filter(
                IssueAssignment.is_active == True,
                (IssueAssignment.staff_user_id == current_user.id)
                | (IssueAssignment.department_id == dept_id if dept_id else False),
            )
            .all()
        )
        issue_ids = [a.issue_id for a in assignments] or ["_none_"]
        q = q.filter((Issue.id.in_(issue_ids)) | (Issue.assigned_department_id == dept_id))
    else:
        q = q.filter(Issue.assigned_department_id != None)

    issues = q.order_by(desc(Issue.updated_at)).all()
    return [
        {
            "id": i.id,
            "reference_code": i.reference_code,
            "title": i.title,
            "description": i.description,
            "status": i.status.value,
            "priority": i.priority.value,
            "category_name": i.category.name if i.category else "",
            "department_name": i.assigned_department.name if i.assigned_department else "",
            "address": i.location.address if i.location else "",
            "ward_area": i.location.ward_area if i.location else "",
            "latitude": i.location.latitude if i.location else None,
            "longitude": i.location.longitude if i.location else None,
            "media_count": len(i.media),
            "has_resolution_evidence": any(
                m.media_type in {MediaType.AFTER_IMAGE, MediaType.EVIDENCE_IMAGE} for m in i.media
            ),
            "assignments": [
                {
                    "id": a.id,
                    "work_instructions": a.work_instructions,
                    "progress_notes": a.progress_notes,
                    "completion_summary": a.completion_summary,
                    "resolution_approved": a.resolution_approved,
                }
                for a in i.assignments
            ],
            "updated_at": i.updated_at.isoformat(),
        }
        for i in issues
    ]


@staff_router.post("/issues/{issue_id}/progress")
async def update_staff_work_progress(
    issue_id: str,
    payload: StaffProgressUpdateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleName.DEPARTMENT_STAFF, RoleName.ADMINISTRATOR)),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")

    if payload.status == IssueStatus.RESOLVED:
        has_after = any(
            m.media_type in {MediaType.AFTER_IMAGE, MediaType.EVIDENCE_IMAGE} for m in issue.media
        )
        if not has_after:
            raise HTTPException(
                status_code=400,
                detail="Before/after completion photograph evidence must be uploaded before marking the issue RESOLVED.",
            )

    prev = issue.status
    issue.status = payload.status
    if payload.status == IssueStatus.RESOLVED:
        issue.resolved_at = datetime.now(timezone.utc)
        if current_user.staff_profile:
            current_user.staff_profile.completed_tasks += 1

    assignment = (
        db.query(IssueAssignment)
        .filter(IssueAssignment.issue_id == issue.id, IssueAssignment.is_active == True)
        .order_by(desc(IssueAssignment.assigned_at))
        .first()
    )
    if assignment:
        if payload.progress_notes:
            assignment.progress_notes = sanitize_text(payload.progress_notes)
        if payload.completion_summary:
            assignment.completion_summary = sanitize_text(payload.completion_summary)
        if payload.status == IssueStatus.RESOLVED:
            assignment.completed_at = datetime.now(timezone.utc)

    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=prev,
            new_status=payload.status,
            updated_by_id=current_user.id,
            explanation=sanitize_text(payload.progress_notes or payload.completion_summary or f"Staff updated status to {payload.status.value}"),
        )
    )
    create_notification(
        db,
        user_id=issue.reporter_id,
        notification_type=NotificationType.RESOLUTION if payload.status == IssueStatus.RESOLVED else NotificationType.STATUS_CHANGE,
        title=f"Progress on {issue.reference_code}: {payload.status.value}",
        message=payload.progress_notes or payload.completion_summary or f"Department updated status to {payload.status.value}.",
        issue_id=issue.id,
    )
    log_audit(db, current_user.id, "STAFF_PROGRESS_UPDATED", "issue", issue.id, {"status": payload.status.value})
    db.commit()

    await ws_manager.broadcast(
        "issue_status_changed",
        {"issue_id": issue.id, "reference_code": issue.reference_code, "new_status": payload.status.value},
    )
    return {"issue_id": issue.id, "status": issue.status.value}


@assignments_router.post("/{issue_id}")
async def assign_issue(
    issue_id: str,
    payload: IssueAssignIn,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(RoleName.ADMINISTRATOR, RoleName.COMMUNITY_MODERATOR)),
):
    issue = db.query(Issue).filter(Issue.id == issue_id, Issue.is_deleted == False).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")
    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")

    db.query(IssueAssignment).filter(IssueAssignment.issue_id == issue.id, IssueAssignment.is_active == True).update(
        {"is_active": False}
    )
    assignment = IssueAssignment(
        issue_id=issue.id,
        department_id=dept.id,
        staff_user_id=payload.staff_user_id,
        assigned_by_id=actor.id,
        work_instructions=sanitize_text(payload.work_instructions) if payload.work_instructions else None,
        is_active=True,
    )
    db.add(assignment)
    prev = issue.status
    issue.assigned_department_id = dept.id
    issue.status = IssueStatus.ASSIGNED
    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=prev,
            new_status=IssueStatus.ASSIGNED,
            updated_by_id=actor.id,
            explanation=f"Assigned to {dept.name}.",
        )
    )
    if payload.staff_user_id:
        create_notification(
            db,
            user_id=payload.staff_user_id,
            notification_type=NotificationType.ASSIGNMENT,
            title=f"New Task Assigned: {issue.reference_code}",
            message=f"You were assigned '{issue.title}' ({issue.priority.value} priority).",
            issue_id=issue.id,
        )
    create_notification(
        db,
        user_id=issue.reporter_id,
        notification_type=NotificationType.ASSIGNMENT,
        title=f"Department Assigned: {issue.reference_code}",
        message=f"Issue assigned to {dept.name} for resolution.",
        issue_id=issue.id,
    )
    log_audit(db, actor.id, "ISSUE_ASSIGNED", "issue", issue.id, {"department": dept.name})
    db.commit()

    await ws_manager.broadcast("issue_assigned", {"issue_id": issue.id, "department": dept.name})
    return {"assignment_id": assignment.id, "issue_id": issue.id, "department": dept.name}


@admin_router.get("/overview")
def admin_overview(
    db: Session = Depends(get_db),
    _actor: User = Depends(require_roles(RoleName.ADMINISTRATOR, RoleName.COMMUNITY_MODERATOR)),
):
    issues = db.query(Issue).filter(Issue.is_deleted == False).all()
    users_count = db.query(User).filter(User.is_deleted == False).count()
    flagged_comments = db.query(IssueComment).filter(IssueComment.is_flagged == True, IssueComment.is_hidden == False).count()
    disputed_verifs = db.query(CommunityVerification).filter(CommunityVerification.is_disputed == True).count()

    return {
        "total_reports": len(issues),
        "pending_verification": sum(1 for i in issues if i.status in {IssueStatus.SUBMITTED, IssueStatus.COMMUNITY_VERIFICATION, IssueStatus.PENDING_REVIEW}),
        "verified_reports": sum(1 for i in issues if i.status == IssueStatus.VERIFIED),
        "critical_issues": sum(1 for i in issues if i.priority == IssuePriority.CRITICAL),
        "assigned_issues": sum(1 for i in issues if i.status in {IssueStatus.ASSIGNED, IssueStatus.IN_PROGRESS}),
        "resolved_issues": sum(1 for i in issues if i.status in {IssueStatus.RESOLVED, IssueStatus.CLOSED}),
        "total_users": users_count,
        "flagged_comments_count": flagged_comments,
        "disputed_verifications_count": disputed_verifs,
    }


@admin_router.get("/users")
def list_users(
    role: Optional[RoleName] = None,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    q = db.query(User).filter(User.is_deleted == False)
    if role:
        q = q.filter(User.role == role)
    users = q.order_by(desc(User.created_at)).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "username": u.username,
            "role": u.role.value,
            "is_active": u.is_active,
            "full_name": u.profile.full_name if u.profile else "",
            "points": u.profile.points if u.profile else 0,
            "level": u.profile.level.value if u.profile else "Beginner",
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@admin_router.patch("/users/{user_id}")
def update_user_role_or_status(
    user_id: str,
    payload: UserRoleUpdateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    role_obj = db.query(UserRole).filter(UserRole.name == payload.role).first()
    if role_obj:
        user.role_id = role_obj.id
    user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active

    if payload.role == RoleName.DEPARTMENT_STAFF and payload.department_id and not user.staff_profile:
        db.add(
            StaffProfile(
                user_id=user.id,
                department_id=payload.department_id,
                employee_code=f"EMP-{user.username.upper()[:8]}",
                designation="Field Officer",
            )
        )
    if payload.role == RoleName.COMMUNITY_MODERATOR and not user.moderator_profile:
        db.add(Moderator(user_id=user.id, assigned_zone="City-Wide"))

    log_audit(db, admin.id, "USER_ROLE_UPDATED", "user", user.id, {"role": payload.role.value, "is_active": user.is_active})
    db.commit()
    return {"id": user.id, "role": user.role.value, "is_active": user.is_active}


@admin_router.post("/duplicates/link")
def link_duplicate_issues(
    payload: DuplicateLinkIn,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(RoleName.COMMUNITY_MODERATOR, RoleName.ADMINISTRATOR)),
):
    source = db.query(Issue).filter(Issue.id == payload.source_issue_id).first()
    target = db.query(Issue).filter(Issue.id == payload.target_issue_id).first()
    if not source or not target or source.id == target.id:
        raise HTTPException(status_code=400, detail="Valid distinct source and target issues are required.")

    rel = IssueRelationship(
        source_issue_id=source.id,
        target_issue_id=target.id,
        relationship_type=RelationshipType.DUPLICATE_OF,
        similarity_score=0.9,
        created_by_id=actor.id,
        notes=sanitize_text(payload.notes) if payload.notes else "Linked by moderator",
    )
    db.add(rel)
    prev = source.status
    source.status = IssueStatus.DUPLICATE_LINKED
    db.add(
        IssueStatusHistory(
            issue_id=source.id,
            previous_status=prev,
            new_status=IssueStatus.DUPLICATE_LINKED,
            updated_by_id=actor.id,
            explanation=f"Linked as duplicate of {target.reference_code}. Original citizen attribution preserved.",
        )
    )
    log_audit(db, actor.id, "DUPLICATE_LINKED", "issue", source.id, {"target_issue_id": target.id})
    db.commit()
    return {"message": f"Linked {source.reference_code} to primary issue {target.reference_code}."}


@admin_router.get("/moderation/queue")
def get_moderation_queue(
    db: Session = Depends(get_db),
    _mod: User = Depends(require_roles(RoleName.COMMUNITY_MODERATOR, RoleName.ADMINISTRATOR)),
):
    flagged_issues = (
        db.query(Issue)
        .filter(Issue.is_deleted == False, (Issue.is_flagged == True) | (Issue.flags_count > 0) | (Issue.status == IssueStatus.PENDING_REVIEW))
        .order_by(desc(Issue.created_at))
        .all()
    )
    flagged_comments = (
        db.query(IssueComment)
        .filter(IssueComment.is_flagged == True, IssueComment.is_hidden == False)
        .all()
    )
    disputed_verifs = (
        db.query(CommunityVerification)
        .filter(CommunityVerification.is_disputed == True)
        .order_by(desc(CommunityVerification.created_at))
        .all()
    )
    return {
        "issues_for_review": [
            {
                "id": i.id,
                "reference_code": i.reference_code,
                "title": i.title,
                "status": i.status.value,
                "priority": i.priority.value,
                "confirmations_count": i.confirmations_count,
                "flags_count": i.flags_count,
                "created_at": i.created_at.isoformat(),
            }
            for i in flagged_issues
        ],
        "flagged_comments": [
            {
                "id": c.id,
                "issue_id": c.issue_id,
                "content": c.content,
                "created_at": c.created_at.isoformat(),
            }
            for c in flagged_comments
        ],
        "disputed_verifications": [
            {
                "id": v.id,
                "issue_id": v.issue_id,
                "action": v.action.value,
                "comment": v.comment,
                "created_at": v.created_at.isoformat(),
            }
            for v in disputed_verifs
        ],
    }


@admin_router.post("/issues/{issue_id}/approve-resolution")
def approve_issue_resolution(
    issue_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.ADMINISTRATOR, RoleName.COMMUNITY_MODERATOR)),
):
    issue = db.query(Issue).filter(Issue.id == issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")
    for a in issue.assignments:
        if a.is_active:
            a.resolution_approved = True
            a.approved_by_id = admin.id
    prev = issue.status
    issue.status = IssueStatus.CLOSED
    db.add(
        IssueStatusHistory(
            issue_id=issue.id,
            previous_status=prev,
            new_status=IssueStatus.CLOSED,
            updated_by_id=admin.id,
            explanation="Resolution evidence reviewed and officially approved.",
        )
    )
    log_audit(db, admin.id, "RESOLUTION_APPROVED", "issue", issue.id)
    db.commit()
    return {"issue_id": issue.id, "status": issue.status.value}


@admin_router.get("/settings")
def get_system_settings(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    rows = db.query(SystemSetting).all()
    return {
        "ai_runtime": {
            "ai_demo_mode": settings.AI_DEMO_MODE,
            "yolo_weights_path": settings.YOLO_WEIGHTS_PATH,
            "yolo_confidence_threshold": settings.YOLO_CONFIDENCE_THRESHOLD,
            "llm_provider": settings.LLM_PROVIDER,
            "llm_model": settings.LLM_MODEL,
            "use_postgis": settings.USE_POSTGIS,
        },
        "custom_settings": [
            {
                "key": s.key,
                "value": json.loads(s.value_json),
                "description": s.description,
                "updated_at": s.updated_at.isoformat(),
            }
            for s in rows
        ],
    }


@admin_router.put("/settings")
def upsert_system_setting(
    payload: SystemSettingUpdateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    s = db.query(SystemSetting).filter(SystemSetting.key == payload.key).first()
    if s:
        s.value_json = json.dumps(payload.value)
        s.description = payload.description or s.description
        s.updated_by_id = admin.id
    else:
        s = SystemSetting(
            key=payload.key,
            value_json=json.dumps(payload.value),
            description=payload.description,
            updated_by_id=admin.id,
        )
        db.add(s)
    log_audit(db, admin.id, "SYSTEM_SETTING_UPDATED", "system_setting", payload.key)
    db.commit()
    return {"key": s.key, "value": json.loads(s.value_json)}


@admin_router.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(RoleName.ADMINISTRATOR)),
):
    logs = db.query(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit).all()
    return [
        {
            "id": l.id,
            "actor_user_id": l.actor_user_id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "details": json.loads(l.details_json) if l.details_json else {},
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
