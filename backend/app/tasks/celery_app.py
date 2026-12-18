"""Celery application and background AI media analysis tasks."""

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "civicai_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)
celery_app.conf.update(
    task_always_eager=settings.CELERY_TASK_ALWAYS_EAGER,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
)


@celery_app.task(name="civicai.analyze_media_async")
def analyze_media_async(media_id: str, file_path: str, media_kind: str) -> dict:
    """Run CV image or video analysis asynchronously and return serialized output."""
    from app.ai.service import get_image_detector, get_video_processor

    if media_kind == "VIDEO":
        res = get_video_processor().analyze(file_path)
        return res.to_dict()
    res = get_image_detector().detect(file_path)
    return res.to_dict()
