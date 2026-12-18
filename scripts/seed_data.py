"""Development Seed Script for CivicAI - Community Hero (Dev/Demo Data Only)."""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import get_password_hash
from app.database.session import Base, SessionLocal, engine
from app.models.ai_ml import AIAnalysisResult, AIModelVersion, MLPrediction
from app.models.community import CommunityVerification, IssueComment, VerificationHistory
from app.models.enums import (
    CitizenLevel,
    IssuePriority,
    IssueStatus,
    NotificationType,
    RoleName,
    VerificationAction,
)
from app.models.gamification import Badge, RewardTransaction, UserBadge
from app.models.issue import (
    Issue,
    IssueAssignment,
    IssueCategory,
    IssueLocation,
    IssueStatusHistory,
)
from app.models.system import Notification, NotificationPreference, SystemSetting
from app.models.user import Department, Moderator, StaffProfile, User, UserProfile, UserRole
from app.services.gamification import compute_level


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("Database already seeded; skipping.")
            return

        # 1. Roles
        roles = {}
        for rname, desc in [
            (RoleName.CITIZEN, "Standard community member"),
            (RoleName.COMMUNITY_MODERATOR, "Community verifier and content moderator"),
            (RoleName.ADMINISTRATOR, "Platform administrator"),
            (RoleName.DEPARTMENT_STAFF, "Municipal resolution staff"),
        ]:
            role_obj = UserRole(name=rname, description=desc, permissions_json="{}")
            db.add(role_obj)
            db.flush()
            roles[rname] = role_obj

        # 2. Departments
        dept_specs = [
            ("Road Maintenance", "ROAD", "Potholes, resurfacing, and carriageway repairs", "roads@civicai.local", 48),
            ("Solid Waste Management", "SWM", "Garbage collection, dustbins, and street sanitation", "waste@civicai.local", 24),
            ("Water & Drainage Department", "WATER", "Water pipe leaks, storm drains, and waterlogging", "water@civicai.local", 36),
            ("Street Lighting & Electrical", "LIGHT", "Streetlight outages, poles, and public electrical faults", "lighting@civicai.local", 36),
            ("Public Works Department", "PWD", "Footpaths, parks, benches, and civic structures", "pwd@civicai.local", 72),
            ("Public Safety & Enforcement", "SAFETY", "Open manholes, exposed wiring, and urgent hazards", "safety@civicai.local", 12),
        ]
        depts = {}
        for name, code, desc, email, sla in dept_specs:
            d = Department(name=name, code=code, description=desc, contact_email=email, sla_hours=sla)
            db.add(d)
            db.flush()
            depts[name] = d

        # 3. Categories
        cat_specs = [
            ("Road Damage", "road-damage", "Potholes, cracked asphalt, and damaged roads", "Construction", "#DC2626", "Road Maintenance", IssuePriority.HIGH),
            ("Garbage & Sanitation", "garbage-sanitation", "Garbage accumulation and unhygienic spots", "Trash2", "#F59E0B", "Solid Waste Management", IssuePriority.MEDIUM),
            ("Overflowing Dustbins", "overflowing-dustbins", "Full or damaged public dustbins", "Trash", "#D97706", "Solid Waste Management", IssuePriority.MEDIUM),
            ("Water Leakage & Drainage", "water-drainage", "Pipe leaks, blocked drains, and waterlogging", "Droplets", "#06B6D4", "Water & Drainage Department", IssuePriority.HIGH),
            ("Broken Streetlights", "broken-streetlights", "Non-working streetlights and dark intersections", "Lightbulb", "#EAB308", "Street Lighting & Electrical", IssuePriority.MEDIUM),
            ("Damaged Public Infrastructure", "damaged-infrastructure", "Broken benches, railings, footpaths, and signage", "Landmark", "#2563EB", "Public Works Department", IssuePriority.MEDIUM),
            ("Unsafe Public Spaces", "unsafe-public-spaces", "Open manholes, exposed wires, and safety hazards", "ShieldAlert", "#B91C1C", "Public Safety & Enforcement", IssuePriority.CRITICAL),
        ]
        cats = {}
        for name, slug, desc, icon, color, dept_name, prio in cat_specs:
            c = IssueCategory(
                name=name,
                slug=slug,
                description=desc,
                icon=icon,
                color=color,
                default_department_id=depts[dept_name].id,
                default_priority=prio,
            )
            db.add(c)
            db.flush()
            cats[name] = c

        # 4. Badges
        badge_specs = [
            ("COMMUNITY_HERO", "Community Hero", "Earned 250+ civic contribution points.", "ShieldCheck", "#2563EB", "points", 250, 50),
            ("LOCAL_OBSERVER", "Local Observer", "Submitted your first verified civic issue report.", "Eye", "#06B6D4", "reports_submitted", 1, 20),
            ("VERIFICATION_CHAMPION", "Verification Champion", "Completed 3+ community verifications.", "CheckCircle2", "#16A34A", "verifications_count", 3, 35),
            ("CLEAN_CITY", "Clean City Contributor", "Reported or verified sanitation improvements.", "Sparkles", "#10B981", "reports_submitted", 2, 25),
            ("ROAD_SAFETY", "Road Safety Advocate", "Helped flag road damage hazards.", "TrafficCone", "#F59E0B", "verifications_count", 2, 25),
            ("WATER_GUARDIAN", "Water Guardian", "Contributed to water and drainage monitoring.", "Droplets", "#0284C7", "points", 120, 30),
            ("PROBLEM_SOLVER", "Problem Solver", "Confirmed resolutions and supported civic action.", "Award", "#7C3AED", "points", 40, 20),
        ]
        badges = {}
        for code, name, desc, icon, color, ctype, thresh, bonus in badge_specs:
            b = Badge(
                code=code,
                name=name,
                description=desc,
                icon=icon,
                color=color,
                criteria_type=ctype,
                threshold=thresh,
                points_bonus=bonus,
            )
            db.add(b)
            db.flush()
            badges[code] = b

        # 5. Demo Users
        def make_user(email, username, password, role, full_name, ward, points=0, reports=0, verifs=0):
            u = User(
                email=email,
                username=username,
                hashed_password=get_password_hash(password),
                role_id=roles[role].id,
                role=role,
            )
            db.add(u)
            db.flush()
            p = UserProfile(
                user_id=u.id,
                full_name=full_name,
                city="Ahmedabad",
                ward_area=ward,
                points=points,
                level=compute_level(points),
                reports_submitted=reports,
                verifications_count=verifs,
            )
            db.add(p)
            db.add(NotificationPreference(user_id=u.id))
            return u

        citizen1 = make_user("citizen@civicai.org", "aarav_citizen", "Citizen@123", RoleName.CITIZEN, "Aarav Patel", "Navrangpura", points=275, reports=4, verifs=5)
        citizen2 = make_user("citizen2@civicai.org", "meera_shah", "Citizen@123", RoleName.CITIZEN, "Meera Shah", "Satellite", points=155, reports=2, verifs=4)
        citizen3 = make_user("citizen3@civicai.org", "rohan_desai", "Citizen@123", RoleName.CITIZEN, "Rohan Desai", "Vastrapur", points=85, reports=2, verifs=2)
        mod1 = make_user("moderator@civicai.org", "kavya_mod", "Moderator@123", RoleName.COMMUNITY_MODERATOR, "Kavya Mehta", "Navrangpura", points=120)
        admin1 = make_user("admin@civicai.org", "vikram_admin", "Admin@123", RoleName.ADMINISTRATOR, "Vikram Joshi", "Central Command", points=0)
        staff1 = make_user("staff@civicai.org", "suresh_staff", "Staff@123", RoleName.DEPARTMENT_STAFF, "Suresh Parmar", "Navrangpura", points=0)

        db.add(Moderator(user_id=mod1.id, assigned_zone="West Zone", reviews_completed=14))
        db.add(
            StaffProfile(
                user_id=staff1.id,
                department_id=depts["Road Maintenance"].id,
                employee_code="EMP-ROAD-01",
                designation="Senior Field Engineer",
                service_zone="Navrangpura & Satellite",
                completed_tasks=9,
            )
        )

        # Award initial badges to citizen1 & citizen2
        db.add(UserBadge(user_id=citizen1.id, badge_id=badges["LOCAL_OBSERVER"].id))
        db.add(UserBadge(user_id=citizen1.id, badge_id=badges["VERIFICATION_CHAMPION"].id))
        db.add(UserBadge(user_id=citizen1.id, badge_id=badges["COMMUNITY_HERO"].id))
        db.add(UserBadge(user_id=citizen2.id, badge_id=badges["LOCAL_OBSERVER"].id))

        # 6. Sample Issues across Ahmedabad
        now = datetime.now(timezone.utc)
        sample_issues = [
            {
                "ref": "CIV-2612-A101",
                "title": "Large pothole near Navrangpura Bus Stand",
                "desc": "There is a large pothole near the society entrance and bus lane. Vehicles are struggling to pass and it may cause accidents.",
                "cat": "Road Damage",
                "dept": "Road Maintenance",
                "reporter": citizen1,
                "status": IssueStatus.ASSIGNED,
                "prio": IssuePriority.HIGH,
                "lat": 23.0372,
                "lng": 72.5618,
                "addr": "Commerce Six Roads, Navrangpura, Ahmedabad",
                "ward": "Navrangpura",
                "confirms": 6,
                "days_ago": 5,
            },
            {
                "ref": "CIV-2612-B202",
                "title": "Overflowing municipal dustbin outside Vastrapur Lake Gate 2",
                "desc": "Public dustbin has been overflowing for 3 days with plastic waste spilling onto the walking track.",
                "cat": "Overflowing Dustbins",
                "dept": "Solid Waste Management",
                "reporter": citizen2,
                "status": IssueStatus.COMMUNITY_VERIFICATION,
                "prio": IssuePriority.MEDIUM,
                "lat": 23.0398,
                "lng": 72.5289,
                "addr": "Vastrapur Lake Rd, Vastrapur, Ahmedabad",
                "ward": "Vastrapur",
                "confirms": 3,
                "days_ago": 2,
            },
            {
                "ref": "CIV-2612-C303",
                "title": "Water pipeline leakage flooding Satellite Cross Road",
                "desc": "Clean drinking water is gushing out of a cracked main pipe creating waterlogging at the corner.",
                "cat": "Water Leakage & Drainage",
                "dept": "Water & Drainage Department",
                "reporter": citizen3,
                "status": IssueStatus.IN_PROGRESS,
                "prio": IssuePriority.CRITICAL,
                "lat": 23.0258,
                "lng": 72.5194,
                "addr": "Jodhpur Cross Road, Satellite, Ahmedabad",
                "ward": "Satellite",
                "confirms": 8,
                "days_ago": 4,
            },
            {
                "ref": "CIV-2612-D404",
                "title": "Dark stretch with 4 broken streetlights near Bodakdev School",
                "desc": "Four consecutive LED streetlights have been off for a week making evening commutes unsafe for students.",
                "cat": "Broken Streetlights",
                "dept": "Street Lighting & Electrical",
                "reporter": citizen1,
                "status": IssueStatus.RESOLVED,
                "prio": IssuePriority.HIGH,
                "lat": 23.0419,
                "lng": 72.5078,
                "addr": "Judges Bungalow Rd, Bodakdev, Ahmedabad",
                "ward": "Bodakdev",
                "confirms": 5,
                "days_ago": 14,
                "resolved_days_ago": 11,
            },
            {
                "ref": "CIV-2612-E505",
                "title": "Open manhole cover near Prahlad Nagar Garden",
                "desc": "Missing manhole lid right next to pedestrian crossing. Immediate safety hazard for children and two-wheelers.",
                "cat": "Unsafe Public Spaces",
                "dept": "Public Safety & Enforcement",
                "reporter": citizen2,
                "status": IssueStatus.PENDING_REVIEW,
                "prio": IssuePriority.CRITICAL,
                "lat": 23.0124,
                "lng": 72.5105,
                "addr": "Prahlad Nagar Garden Rd, Ahmedabad",
                "ward": "Prahlad Nagar",
                "confirms": 4,
                "days_ago": 1,
            },
            {
                "ref": "CIV-2612-F606",
                "title": "Cracked asphalt shoulder near Navrangpura University Gate",
                "desc": "Edge of road surface has crumbled near the university entrance causing cyclists to swerve into traffic.",
                "cat": "Road Damage",
                "dept": "Road Maintenance",
                "reporter": citizen3,
                "status": IssueStatus.RESOLVED,
                "prio": IssuePriority.MEDIUM,
                "lat": 23.0381,
                "lng": 72.5485,
                "addr": "Gujarat University Rd, Navrangpura, Ahmedabad",
                "ward": "Navrangpura",
                "confirms": 4,
                "days_ago": 35,
                "resolved_days_ago": 32,
            },
            {
                "ref": "CIV-2612-G707",
                "title": "Garbage accumulation behind Maninagar Market Lane",
                "desc": "Uncollected commercial waste pile blocking service alley and causing strong odor.",
                "cat": "Garbage & Sanitation",
                "dept": "Solid Waste Management",
                "reporter": citizen1,
                "status": IssueStatus.CLOSED,
                "prio": IssuePriority.MEDIUM,
                "lat": 22.9962,
                "lng": 72.6031,
                "addr": "Maninagar Railway Crossing Rd, Ahmedabad",
                "ward": "Maninagar",
                "confirms": 5,
                "days_ago": 45,
                "resolved_days_ago": 43,
            },
        ]

        created_issues = []
        for idx, item in enumerate(sample_issues):
            created_at = now - timedelta(days=item["days_ago"])
            resolved_at = (
                now - timedelta(days=item["resolved_days_ago"])
                if "resolved_days_ago" in item
                else None
            )
            issue = Issue(
                reference_code=item["ref"],
                title=item["title"],
                description=item["desc"],
                language="en",
                reporter_id=item["reporter"].id,
                category_id=cats[item["cat"]].id,
                assigned_department_id=depts[item["dept"]].id,
                status=item["status"],
                priority=item["prio"],
                severity_score=0.85 if item["prio"] in {IssuePriority.HIGH, IssuePriority.CRITICAL} else 0.55,
                ai_suggested_category=item["cat"],
                ai_summary=item["desc"][:120],
                ai_keywords_json=json.dumps(["civic", item["ward"].lower(), item["cat"].lower()]),
                confirmations_count=item["confirms"],
                verification_score=float(item["confirms"]),
                followers_count=idx + 2,
                support_count=idx + 3,
                created_at=created_at,
                updated_at=created_at,
                resolved_at=resolved_at,
            )
            db.add(issue)
            db.flush()

            db.add(
                IssueLocation(
                    issue_id=issue.id,
                    latitude=item["lat"],
                    longitude=item["lng"],
                    address=item["addr"],
                    ward_area=item["ward"],
                    city="Ahmedabad",
                    geom=f"POINT({item['lng']} {item['lat']})",
                )
            )
            db.add(
                IssueStatusHistory(
                    issue_id=issue.id,
                    previous_status=None,
                    new_status=IssueStatus.SUBMITTED,
                    updated_by_id=item["reporter"].id,
                    explanation="Citizen report submitted.",
                    created_at=created_at,
                )
            )
            if item["status"] != IssueStatus.SUBMITTED:
                db.add(
                    IssueStatusHistory(
                        issue_id=issue.id,
                        previous_status=IssueStatus.SUBMITTED,
                        new_status=item["status"],
                        updated_by_id=mod1.id,
                        explanation=f"Lifecycle progressed to {item['status'].value}.",
                        created_at=created_at + timedelta(hours=4),
                    )
                )

            if item["status"] in {IssueStatus.ASSIGNED, IssueStatus.IN_PROGRESS, IssueStatus.RESOLVED, IssueStatus.CLOSED}:
                db.add(
                    IssueAssignment(
                        issue_id=issue.id,
                        department_id=depts[item["dept"]].id,
                        staff_user_id=staff1.id if item["dept"] == "Road Maintenance" else None,
                        assigned_by_id=admin1.id,
                        work_instructions="Verify site safety perimeter, repair defect, and upload after-photo.",
                        resolution_approved=item["status"] == IssueStatus.CLOSED,
                    )
                )
            created_issues.append(issue)

        # Sample community verification & comment
        v = CommunityVerification(
            issue_id=created_issues[0].id,
            user_id=citizen2.id,
            action=VerificationAction.CONFIRM_EXISTS,
            comment="Confirmed while commuting past Commerce Six Roads this morning.",
            distance_meters=320.0,
            weight=1.25,
        )
        db.add(v)
        db.flush()
        db.add(
            VerificationHistory(
                verification_id=v.id,
                issue_id=created_issues[0].id,
                user_id=citizen2.id,
                action=VerificationAction.CONFIRM_EXISTS,
                note=v.comment,
            )
        )
        db.add(
            IssueComment(
                issue_id=created_issues[0].id,
                user_id=mod1.id,
                content="Escalated to Road Maintenance priority queue due to heavy bus-lane traffic.",
                is_moderator_announcement=True,
            )
        )

        # Sample Reward Transactions
        for u, pts, act, reason in [
            (citizen1, 100, "VALID_REPORT", "Verified civic reports submitted"),
            (citizen1, 125, "ACCURATE_VERIFICATION", "Community verification contributions"),
            (citizen2, 85, "VALID_REPORT", "Neighborhood reports submitted"),
            (citizen3, 55, "VALID_REPORT", "Reported infrastructure issues"),
        ]:
            db.add(RewardTransaction(user_id=u.id, action_type=act, points_delta=pts, reason=reason))

        # AI Model Version record & System Settings
        db.add(
            AIModelVersion(
                model_name="civic-priority-rf",
                model_type="priority",
                version="1.0.0",
                is_demo_mode=False,
                is_active=True,
            )
        )
        db.add(
            SystemSetting(
                key="gamification_point_rules",
                value_json=json.dumps({
                    "VALID_REPORT": 25,
                    "ACCURATE_VERIFICATION": 10,
                    "SUPPORTING_EVIDENCE": 15,
                    "COMMUNITY_PARTICIPATION": 5,
                    "RESOLUTION_CONFIRMATION": 15,
                }),
                description="Configurable gamification point awards",
            )
        )
        db.add(
            Notification(
                user_id=citizen1.id,
                issue_id=created_issues[0].id,
                notification_type=NotificationType.ASSIGNMENT,
                title="Road Maintenance Assigned",
                message="Your report CIV-2612-A101 has been assigned to Road Maintenance.",
            )
        )

        db.commit()
        print("CivicAI demo dataset seeded successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
