"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings for CivicAI backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "CivicAI - Community Hero"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production-64chars-minimum-0123456789"
    REFRESH_SECRET_KEY: str = "dev-refresh-secret-key-change-in-production-0123456789abcdef"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database
    DATABASE_URL: str = "sqlite:///./civicai_dev.db"
    USE_POSTGIS: bool = False

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    CELERY_TASK_ALWAYS_EAGER: bool = True

    # Storage
    STORAGE_BACKEND: str = "local"
    UPLOAD_DIR: str = str(Path(__file__).resolve().parents[3] / "uploads")
    MAX_IMAGE_SIZE_MB: int = 10
    MAX_VIDEO_SIZE_MB: int = 50
    S3_ENDPOINT_URL: str = ""
    S3_BUCKET_NAME: str = "civicai-media"
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_REGION: str = "us-east-1"

    # AI / Computer Vision
    AI_DEMO_MODE: bool = True
    YOLO_WEIGHTS_PATH: str = str(
        Path(__file__).resolve().parents[3] / "ai_models" / "weights" / "civic_yolov8n.pt"
    )
    YOLO_CONFIDENCE_THRESHOLD: float = 0.35
    AI_DEVICE: str = "cpu"
    VIDEO_FRAME_INTERVAL_SEC: int = 2
    MAX_VIDEO_FRAMES: int = 15

    # NLP & Embeddings
    NLP_MODEL_NAME: str = "distilbert-base-multilingual-cased"
    SENTENCE_TRANSFORMER_MODEL: str = "all-MiniLM-L6-v2"
    DEFAULT_LANGUAGE: str = "en"

    # Generative AI Provider (none | openai | gemini | openai_compatible)
    LLM_PROVIDER: str = "none"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    LLM_MAX_TOKENS: int = 600
    LLM_RATE_LIMIT_PER_MIN: int = 20

    # External Notifications (disabled unless configured)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@civicai.local"
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    WHATSAPP_API_TOKEN: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
