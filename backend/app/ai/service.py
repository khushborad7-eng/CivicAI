"""Backend AI Service Wrappers for CV, Video, NLP, and Duplicate Detection."""

from pathlib import Path
from typing import Optional

from app.core.config import settings
from ai_models.duplicate_detection.engine import DuplicateDetectionEngine
from ai_models.image_detection.detector import CivicImageDetector
from ai_models.nlp.analyzer import CivicNLPAnalyzer
from ai_models.video_processing.processor import CivicVideoProcessor

_image_detector: Optional[CivicImageDetector] = None
_video_processor: Optional[CivicVideoProcessor] = None
_nlp_analyzer: Optional[CivicNLPAnalyzer] = None
_duplicate_engine: Optional[DuplicateDetectionEngine] = None


def get_image_detector() -> CivicImageDetector:
    global _image_detector
    if _image_detector is None:
        _image_detector = CivicImageDetector(
            weights_path=settings.YOLO_WEIGHTS_PATH,
            confidence_threshold=settings.YOLO_CONFIDENCE_THRESHOLD,
            device=settings.AI_DEVICE,
            allow_demo_fallback=settings.AI_DEMO_MODE,
        )
    return _image_detector


def get_video_processor() -> CivicVideoProcessor:
    global _video_processor
    if _video_processor is None:
        _video_processor = CivicVideoProcessor(
            image_detector=get_image_detector(),
            frame_interval_sec=settings.VIDEO_FRAME_INTERVAL_SEC,
            max_frames=settings.MAX_VIDEO_FRAMES,
        )
    return _video_processor


def get_nlp_analyzer() -> CivicNLPAnalyzer:
    global _nlp_analyzer
    if _nlp_analyzer is None:
        _nlp_analyzer = CivicNLPAnalyzer(hf_model_name=settings.NLP_MODEL_NAME)
    return _nlp_analyzer


def get_duplicate_engine() -> DuplicateDetectionEngine:
    global _duplicate_engine
    if _duplicate_engine is None:
        _duplicate_engine = DuplicateDetectionEngine(
            embedding_model_name=settings.SENTENCE_TRANSFORMER_MODEL
        )
    return _duplicate_engine
