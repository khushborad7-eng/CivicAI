"""Aggregated v1 API router."""

from fastapi import APIRouter

from app.api.v1.endpoints.admin_org import (
    admin_router,
    assignments_router,
    categories_router,
    departments_router,
    staff_router,
)
from app.api.v1.endpoints.ai_ml import (
    ai_chat_router,
    ai_gen_router,
    ai_image_router,
    ai_nlp_router,
    ai_video_router,
    ml_router,
)
from app.api.v1.endpoints.auth import auth_router, users_router
from app.api.v1.endpoints.community import (
    comments_router,
    follow_router,
    support_router,
    verification_router,
)
from app.api.v1.endpoints.gamification_notifications import (
    gamification_router,
    leaderboard_router,
    notifications_router,
)
from app.api.v1.endpoints.health import health_router, ws_router
from app.api.v1.endpoints.issues import issues_router, media_router
from app.api.v1.endpoints.maps_analytics import (
    analytics_router,
    impact_router,
    maps_router,
    reports_router,
)

api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(media_router)
api_v1_router.include_router(issues_router)
api_v1_router.include_router(categories_router)
api_v1_router.include_router(departments_router)
api_v1_router.include_router(staff_router)
api_v1_router.include_router(assignments_router)
api_v1_router.include_router(verification_router)
api_v1_router.include_router(comments_router)
api_v1_router.include_router(follow_router)
api_v1_router.include_router(support_router)
api_v1_router.include_router(ai_image_router)
api_v1_router.include_router(ai_video_router)
api_v1_router.include_router(ai_nlp_router)
api_v1_router.include_router(ai_gen_router)
api_v1_router.include_router(ai_chat_router)
api_v1_router.include_router(ml_router)
api_v1_router.include_router(maps_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(impact_router)
api_v1_router.include_router(gamification_router)
api_v1_router.include_router(leaderboard_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(reports_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(health_router)
api_v1_router.include_router(ws_router)
