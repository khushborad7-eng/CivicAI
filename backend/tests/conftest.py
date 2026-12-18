"""Pytest fixtures for isolated CivicAI API integration tests."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(BACKEND_DIR))

os.environ["DATABASE_URL"] = "sqlite:///./test_civicai.db"
os.environ["USE_POSTGIS"] = "false"

from app.core.rate_limit import rate_limiter
from app.core.security import get_password_hash
from app.database.session import Base, get_db
from app.main import app
from app.models.enums import IssuePriority, RoleName
from app.models.gamification import Badge
from app.models.issue import IssueCategory
from app.models.user import Department, StaffProfile, User, UserProfile, UserRole

TEST_DB_PATH = Path("./test_civicai.db")


@pytest.fixture(scope="module")
def test_engine():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    engine = create_engine("sqlite:///./test_civicai.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture(scope="module")
def db_session_factory(test_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    # Seed base roles, departments, categories, badges, and staff/admin/mod accounts once for tests
    db = TestingSessionLocal()
    try:
        roles = {}
        for rname in RoleName:
            r = UserRole(name=rname, description=rname.value, permissions_json="{}")
            db.add(r)
            db.flush()
            roles[rname] = r

        dept = Department(name="Road Maintenance", code="ROAD", sla_hours=48)
        db.add(dept)
        db.flush()

        cat = IssueCategory(
            name="Road Damage",
            slug="road-damage",
            description="Potholes and damaged asphalt",
            default_department_id=dept.id,
            default_priority=IssuePriority.HIGH,
        )
        db.add(cat)

        db.add(
            Badge(
                code="LOCAL_OBSERVER",
                name="Local Observer",
                description="Submitted first issue",
                criteria_type="reports_submitted",
                threshold=1,
                points_bonus=20,
            )
        )

        for email, uname, pwd, role in [
            ("mod@example.com", "mod_user", "TestPass@123", RoleName.COMMUNITY_MODERATOR),
            ("admin@example.com", "admin_user", "TestPass@123", RoleName.ADMINISTRATOR),
            ("staff@example.com", "staff_user", "TestPass@123", RoleName.DEPARTMENT_STAFF),
        ]:
            u = User(
                email=email,
                username=uname,
                hashed_password=get_password_hash(pwd),
                role_id=roles[role].id,
                role=role,
            )
            db.add(u)
            db.flush()
            db.add(UserProfile(user_id=u.id, full_name=uname, city="Ahmedabad", ward_area="Navrangpura"))
            if role == RoleName.DEPARTMENT_STAFF:
                db.add(
                    StaffProfile(
                        user_id=u.id,
                        department_id=dept.id,
                        employee_code="EMP-TEST-1",
                        designation="Field Engineer",
                    )
                )
        db.commit()
    finally:
        db.close()

    return TestingSessionLocal


@pytest.fixture()
def client(db_session_factory):
    rate_limiter.reset()

    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
