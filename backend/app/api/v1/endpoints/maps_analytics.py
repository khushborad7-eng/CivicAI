"""Geospatial Maps, Real-DB Analytics, Community Impact Dashboard, and Reports Export endpoints."""

import csv
import io
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ai_models.duplicate_detection.engine import haversine_meters
from app.api.deps import get_current_user, get_current_user_optional, require_roles
from app.database.session import get_db
from app.ml.service import get_predictive_engine
from app.models.community import CommunityVerification
from app.models.enums import IssuePriority, IssueStatus, RoleName
from app.models.issue import Issue, IssueCategory, IssueLocation
from app.models.user import Department, User

maps_router = APIRouter(prefix="/maps", tags=["Maps & GIS"])
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])
impact_router = APIRouter(prefix="/impact", tags=["Community Impact"])
reports_router = APIRouter(prefix="/reports", tags=["Reports Export"])


def _filter_issues(
    db: Session,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    category_id: Optional[str] = None,
    department_id: Optional[str] = None,
    status_filter: Optional[IssueStatus] = None,
    ward_area: Optional[str] = None,
) -> List[Issue]:
    q = db.query(Issue).filter(Issue.is_deleted == False)
    if start_date:
        q = q.filter(Issue.created_at >= start_date)
    if end_date:
        q = q.filter(Issue.created_at <= end_date)
    if category_id:
        q = q.filter(Issue.category_id == category_id)
    if department_id:
        q = q.filter(Issue.assigned_department_id == department_id)
    if status_filter:
        q = q.filter(Issue.status == status_filter)
    if ward_area:
        q = q.join(IssueLocation, Issue.id == IssueLocation.issue_id).filter(
            IssueLocation.ward_area.ilike(f"%{ward_area.strip()}%")
        )
    return q.all()


@maps_router.get("/issues")
def get_map_issues(
    category_id: Optional[str] = None,
    priority: Optional[IssuePriority] = None,
    status_filter: Optional[IssueStatus] = Query(default=None, alias="status"),
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius_meters: Optional[float] = Query(default=5000.0, ge=100, le=50000),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> Dict[str, Any]:
    """Return privacy-safe map markers (no reporter emails, phones, or private PII)."""
    q = db.query(Issue).filter(Issue.is_deleted == False)
    if not current_user or current_user.role == RoleName.CITIZEN:
        q = q.filter(Issue.is_public == True)
    elif current_user.role == RoleName.DEPARTMENT_STAFF and current_user.staff_profile:
        q = q.filter(Issue.assigned_department_id == current_user.staff_profile.department_id)

    if category_id:
        q = q.filter(Issue.category_id == category_id)
    if priority:
        q = q.filter(Issue.priority == priority)
    if status_filter:
        q = q.filter(Issue.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        q = q.join(IssueLocation, Issue.id == IssueLocation.issue_id).filter(
            (Issue.title.ilike(term)) | (IssueLocation.address.ilike(term)) | (IssueLocation.ward_area.ilike(term))
        )

    issues = q.all()
    markers: List[Dict[str, Any]] = []
    for i in issues:
        if not i.location:
            continue
        dist = None
        if lat is not None and lng is not None:
            dist = haversine_meters(lat, lng, i.location.latitude, i.location.longitude)
            if dist > (radius_meters or 5000.0):
                continue
        markers.append(
            {
                "id": i.id,
                "reference_code": i.reference_code,
                "title": i.title,
                "status": i.status.value,
                "priority": i.priority.value,
                "category_id": i.category_id,
                "category_name": i.category.name if i.category else "General",
                "category_color": i.category.color if i.category else "#2563EB",
                "confirmations_count": i.confirmations_count,
                "verification_score": i.verification_score,
                "latitude": i.location.latitude,
                "longitude": i.location.longitude,
                "address": i.location.address,
                "ward_area": i.location.ward_area,
                "distance_meters": round(dist, 1) if dist is not None else None,
                "created_at": i.created_at.isoformat(),
            }
        )

    hotspots = get_predictive_engine().detect_hotspots(
        [
            {
                "latitude": m["latitude"],
                "longitude": m["longitude"],
                "category": m["category_name"],
                "ward_area": m["ward_area"],
            }
            for m in markers
        ]
    )
    return {"markers": markers, "total": len(markers), "hotspots": hotspots}


@analytics_router.get("/overview")
@impact_router.get("/dashboard")
def get_impact_and_analytics(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    category_id: Optional[str] = None,
    department_id: Optional[str] = None,
    status_filter: Optional[IssueStatus] = Query(default=None, alias="status"),
    ward_area: Optional[str] = None,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Compute real database analytics and community impact metrics with dynamic filters."""
    issues = _filter_issues(db, start_date, end_date, category_id, department_id, status_filter, ward_area)
    total = len(issues)

    verified_statuses = {
        IssueStatus.VERIFIED,
        IssueStatus.ASSIGNED,
        IssueStatus.IN_PROGRESS,
        IssueStatus.RESOLVED,
        IssueStatus.CLOSED,
    }
    resolved_statuses = {IssueStatus.RESOLVED, IssueStatus.CLOSED}

    verified = sum(1 for i in issues if i.status in verified_statuses)
    resolved = sum(1 for i in issues if i.status in resolved_statuses)
    pending = sum(
        1 for i in issues if i.status not in resolved_statuses and i.status != IssueStatus.REJECTED
    )

    resolution_hours: List[float] = []
    for i in issues:
        if i.resolved_at and i.created_at:
            diff = (i.resolved_at - i.created_at).total_seconds() / 3600.0
            if diff >= 0:
                resolution_hours.append(diff)
    avg_res_hours = round(sum(resolution_hours) / len(resolution_hours), 1) if resolution_hours else 0.0

    contributors_set = {i.reporter_id for i in issues}
    verifiers = db.query(CommunityVerification.user_id).distinct().all()
    for (uid,) in verifiers:
        contributors_set.add(uid)

    cat_counter: Counter = Counter()
    status_counter: Counter = Counter()
    area_counter: Counter = Counter()
    monthly_map: Dict[str, Dict[str, int]] = defaultdict(lambda: {"reported": 0, "resolved": 0})
    dept_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"name": "Unassigned", "total": 0, "resolved": 0})
    hotspot_pts: List[Dict[str, Any]] = []

    for i in issues:
        cname = i.category.name if i.category else "Other"
        cat_counter[cname] += 1
        status_counter[i.status.value] += 1
        month_key = i.created_at.strftime("%Y-%m")
        monthly_map[month_key]["reported"] += 1
        if i.status in resolved_statuses:
            monthly_map[month_key]["resolved"] += 1
        if i.location:
            ward = i.location.ward_area or i.location.city
            area_counter[ward] += 1
            hotspot_pts.append(
                {
                    "latitude": i.location.latitude,
                    "longitude": i.location.longitude,
                    "category": cname,
                    "ward_area": ward,
                }
            )
        if i.assigned_department:
            d = dept_stats[i.assigned_department.id]
            d["name"] = i.assigned_department.name
            d["total"] += 1
            if i.status in resolved_statuses:
                d["resolved"] += 1

    monthly_trends = [
        {"month": m, "reported": vals["reported"], "resolved": vals["resolved"]}
        for m, vals in sorted(monthly_map.items())
    ]

    department_performance = [
        {
            "department_id": did,
            "name": data["name"],
            "total_assigned": data["total"],
            "resolved": data["resolved"],
            "resolution_rate": round((data["resolved"] / data["total"]) * 100, 1) if data["total"] else 0.0,
        }
        for did, data in dept_stats.items()
    ]

    return {
        "kpis": {
            "total_issues": total,
            "verified_issues": verified,
            "resolved_issues": resolved,
            "pending_issues": pending,
            "active_contributors": len(contributors_set),
            "verification_rate": round((verified / total) * 100, 1) if total else 0.0,
            "resolution_rate": round((resolved / total) * 100, 1) if total else 0.0,
            "avg_resolution_hours": avg_res_hours,
        },
        "category_distribution": [{"name": k, "count": v} for k, v in cat_counter.most_common()],
        "status_distribution": [{"status": k, "count": v} for k, v in status_counter.items()],
        "top_areas": [{"ward_area": k, "count": v} for k, v in area_counter.most_common(8)],
        "monthly_trends": monthly_trends,
        "department_performance": department_performance,
        "hotspots": get_predictive_engine().detect_hotspots(hotspot_pts),
    }


@reports_router.get("/export")
def export_issues_report(
    format: str = Query("csv", pattern=r"^(csv|json)$"),
    status_filter: Optional[IssueStatus] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles(RoleName.ADMINISTRATOR, RoleName.COMMUNITY_MODERATOR)),
):
    issues = _filter_issues(db, status_filter=status_filter)
    rows = [
        {
            "reference_code": i.reference_code,
            "title": i.title,
            "category": i.category.name if i.category else "",
            "status": i.status.value,
            "priority": i.priority.value,
            "confirmations": i.confirmations_count,
            "ward_area": i.location.ward_area if i.location else "",
            "address": i.location.address if i.location else "",
            "department": i.assigned_department.name if i.assigned_department else "",
            "created_at": i.created_at.isoformat(),
            "resolved_at": i.resolved_at.isoformat() if i.resolved_at else "",
        }
        for i in issues
    ]
    if format == "json":
        return {"count": len(rows), "records": rows}

    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    else:
        buf.write("reference_code,title,status\n")
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=civicai_issues_report.csv"},
    )
