"""AI model versioning, AI analysis results, and ML predictive outputs."""

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import new_uuid, utcnow


class AIModelVersion(Base):
    __tablename__ = "ai_model_versions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    model_name = Column(String(100), nullable=False, index=True)
    model_type = Column(String(50), nullable=False)  # yolo, video, nlp, embedding, priority, resolution_eta
    version = Column(String(40), nullable=False)
    weights_path = Column(String(500), nullable=True)
    metrics_json = Column(Text, nullable=True)
    is_demo_mode = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AIAnalysisResult(Base):
    __tablename__ = "ai_analysis_results"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=True, index=True)
    media_id = Column(String(36), ForeignKey("issue_media.id", ondelete="SET NULL"), nullable=True)
    model_version_id = Column(String(36), ForeignKey("ai_model_versions.id", ondelete="SET NULL"), nullable=True)
    analysis_type = Column(String(50), nullable=False)  # image_cv, video_cv, nlp, duplicate, generative
    is_demo_fallback = Column(Boolean, default=True, nullable=False)
    status = Column(String(30), default="COMPLETED", nullable=False)
    detected_classes_json = Column(Text, nullable=True)
    confidence_score = Column(Float, nullable=True)
    raw_output_json = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    issue = relationship("Issue", back_populates="ai_results")


class MLPrediction(Base):
    __tablename__ = "ml_predictions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    issue_id = Column(String(36), ForeignKey("issues.id", ondelete="CASCADE"), nullable=True, index=True)
    model_version_id = Column(String(36), ForeignKey("ai_model_versions.id", ondelete="SET NULL"), nullable=True)
    prediction_type = Column(String(50), nullable=False)  # priority, resolution_time, recurring, hotspot
    predicted_label = Column(String(100), nullable=True)
    predicted_value = Column(Float, nullable=True)
    uncertainty_range = Column(String(100), nullable=True)
    confidence = Column(Float, nullable=True)
    factors_json = Column(Text, nullable=True)
    disclaimer = Column(String(300), default="Estimated using historical patterns; not an official SLA deadline.", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    issue = relationship("Issue", back_populates="ml_predictions")
