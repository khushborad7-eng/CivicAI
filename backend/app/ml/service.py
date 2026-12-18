"""ML prediction service singleton."""

from typing import Optional
from ai_models.prediction.predictor import CivicPredictiveEngine

_predictor: Optional[CivicPredictiveEngine] = None


def get_predictive_engine() -> CivicPredictiveEngine:
    global _predictor
    if _predictor is None:
        _predictor = CivicPredictiveEngine()
    return _predictor
