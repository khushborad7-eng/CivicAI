"""Authentication and User Profile endpoints (/api/v1/auth, /api/v1/users)."""

from datetime import datetime, timezone
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.rate_limit import rate_limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    get_password_hash,
    sanitize_text,
    verify_password,
)
from app.database.session import get_db
from app.models.enums import IssueStatus, RoleName
from app.models.issue import Issue
from app.models.system import NotificationPreference
from app.models.user import RefreshToken, User, UserProfile, UserRole
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserProfileUpdate,
)
from app.services.notifications import log_audit

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
users_router = APIRouter(prefix="/users", tags=["Users"])


def _ensure_role(db: Session, role_name: RoleName) -> UserRole:
    role_obj = db.query(UserRole).filter(UserRole.name == role_name).first()
    if not role_obj:
        role_obj = UserRole(
            name=role_name,
            description=f"{role_name.value} standard role",
            permissions_json="{}",
        )
        db.add(role_obj)
        db.flush()
    return role_obj


@auth_router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    rate_limiter.check(f"register:{payload.email}", 10, 60)

    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=400, detail="Email is already registered.")
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username is already taken.")

    role_obj = _ensure_role(db, RoleName.CITIZEN)
    user = User(
        email=payload.email.lower(),
        username=sanitize_text(payload.username),
        hashed_password=get_password_hash(payload.password),
        role_id=role_obj.id,
        role=RoleName.CITIZEN,
        preferred_language=payload.preferred_language,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        full_name=sanitize_text(payload.full_name),
        city=sanitize_text(payload.city),
        ward_area=sanitize_text(payload.ward_area) if payload.ward_area else None,
    )
    db.add(profile)
    db.add(NotificationPreference(user_id=user.id))
    log_audit(db, user.id, "USER_REGISTERED", "user", user.id)
    db.commit()
    db.refresh(user)
    return user


@auth_router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.email_or_username.strip().lower()
    rate_limiter.check(f"login:{identifier}", 15, 60)

    user = (
        db.query(User)
        .filter(
            ((User.email == identifier) | (User.username == payload.email_or_username.strip())),
            User.is_deleted == False,
        )
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

    access_token = create_access_token(user.id, user.role.value)
    refresh_token, jti, expires_at = create_refresh_token(user.id, user.role.value)

    db.add(RefreshToken(user_id=user.id, jti=jti, expires_at=expires_at))
    user.last_login_at = datetime.now(timezone.utc)
    log_audit(db, user.id, "USER_LOGIN", "user", user.id)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@auth_router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_refresh_token(payload.refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))

    jti = decoded.get("jti")
    user_id = decoded.get("sub")
    stored = db.query(RefreshToken).filter(RefreshToken.jti == jti, RefreshToken.user_id == user_id).first()
    if not stored or stored.revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked or invalid.")

    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    new_access = create_access_token(user.id, user.role.value)
    new_refresh, new_jti, new_exp = create_refresh_token(user.id, user.role.value)
    stored.revoked = True
    stored.replaced_by_jti = new_jti
    db.add(RefreshToken(user_id=user.id, jti=new_jti, expires_at=new_exp))
    db.commit()

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@auth_router.post("/logout")
def logout(payload: RefreshRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        decoded = decode_refresh_token(payload.refresh_token)
        jti = decoded.get("jti")
        stored = db.query(RefreshToken).filter(RefreshToken.jti == jti, RefreshToken.user_id == current_user.id).first()
        if stored:
            stored.revoked = True
            db.commit()
    except Exception:
        pass
    return {"message": "Logged out successfully."}


@auth_router.post("/forgot-password")
def forgot_password(email: str):
    return {
        "message": (
            f"If an account exists for {email}, password reset instructions would be dispatched "
            "(external SMTP delivery requires SMTP configuration)."
        )
    }


@users_router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@users_router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id, full_name=current_user.username)
        db.add(profile)

    if payload.full_name is not None:
        profile.full_name = sanitize_text(payload.full_name)
    if payload.bio is not None:
        profile.bio = sanitize_text(payload.bio)
    if payload.city is not None:
        profile.city = sanitize_text(payload.city)
    if payload.ward_area is not None:
        profile.ward_area = sanitize_text(payload.ward_area)
    if payload.latitude is not None:
        profile.latitude = payload.latitude
    if payload.longitude is not None:
        profile.longitude = payload.longitude
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language

    db.commit()
    db.refresh(current_user)
    return current_user


@users_router.get("/me/stats")
def get_my_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    my_issues = db.query(Issue).filter(Issue.reporter_id == current_user.id, Issue.is_deleted == False).all()
    total = len(my_issues)
    verified = sum(
        1
        for i in my_issues
        if i.status in {IssueStatus.VERIFIED, IssueStatus.ASSIGNED, IssueStatus.IN_PROGRESS, IssueStatus.RESOLVED, IssueStatus.CLOSED}
    )
    resolved = sum(1 for i in my_issues if i.status in {IssueStatus.RESOLVED, IssueStatus.CLOSED})
    pending = sum(
        1
        for i in my_issues
        if i.status in {IssueStatus.SUBMITTED, IssueStatus.AI_ANALYSIS, IssueStatus.COMMUNITY_VERIFICATION, IssueStatus.PENDING_REVIEW, IssueStatus.ASSIGNED, IssueStatus.IN_PROGRESS, IssueStatus.REOPENED}
    )
    profile = current_user.profile
    return {
        "total_reports": total,
        "verified_reports": verified,
        "pending_reports": pending,
        "resolved_reports": resolved,
        "points": profile.points if profile else 0,
        "level": profile.level.value if profile else "Beginner",
        "verifications_count": profile.verifications_count if profile else 0,
        "trust_score": profile.trust_score if profile else 1.0,
    }
