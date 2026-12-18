"""Scikit-learn Predictive Insights Engine: Priority, Resolution ETA, Hotspots (DBSCAN), Recurring, Trends."""

import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
from sklearn.cluster import DBSCAN

from ai_models.training.train_models import CATEGORY_RISK_WEIGHTS, train_and_evaluate

FEATURE_LABELS = [
    "Category risk profile",
    "Reported/NLP severity score",
    "AI vision detection confidence",
    "Community confirmations",
    "Community support count",
    "Historical recurring area density",
    "Description urgency signal",
]


class CivicPredictiveEngine:
    """Loads or trains serialized Scikit-learn models and provides geospatial/trend predictions."""

    def __init__(self, artifacts_dir: Optional[Path] = None) -> None:
        self.artifacts_dir = artifacts_dir or (Path(__file__).resolve().parents[1] / "artifacts")
        self.priority_model = None
        self.eta_model = None
        self.metrics: Dict[str, Any] = {}
        self._ensure_models_loaded()

    def _ensure_models_loaded(self) -> None:
        p_path = self.artifacts_dir / "priority_model.joblib"
        e_path = self.artifacts_dir / "resolution_eta_model.joblib"
        m_path = self.artifacts_dir / "model_metrics.json"
        if not (p_path.is_file() and e_path.is_file() and m_path.is_file()):
            self.metrics = train_and_evaluate(self.artifacts_dir)
        else:
            with open(m_path, "r", encoding="utf-8") as f:
                self.metrics = json.load(f)
        self.priority_model = joblib.load(p_path)
        self.eta_model = joblib.load(e_path)

    def _build_features(
        self,
        category_name: str,
        severity_score: float,
        ai_confidence: float,
        confirmations_count: int,
        support_count: int,
        recurring_area_count: int,
        description_urgency: float,
    ) -> np.ndarray:
        cat_risk = CATEGORY_RISK_WEIGHTS.get(category_name, 0.55)
        return np.array(
            [[
                float(cat_risk),
                float(np.clip(severity_score, 0.0, 1.0)),
                float(np.clip(ai_confidence, 0.0, 1.0)),
                float(min(confirmations_count / 20.0, 1.0)),
                float(min(support_count / 30.0, 1.0)),
                float(min(recurring_area_count / 5.0, 1.0)),
                float(np.clip(description_urgency, 0.0, 1.0)),
            ]],
            dtype=float,
        )

    def predict_priority(
        self,
        category_name: str,
        severity_score: float = 0.5,
        ai_confidence: float = 0.0,
        confirmations_count: int = 0,
        support_count: int = 0,
        recurring_area_count: int = 0,
        description_urgency: float = 0.5,
    ) -> Dict[str, Any]:
        X = self._build_features(
            category_name,
            severity_score,
            ai_confidence,
            confirmations_count,
            support_count,
            recurring_area_count,
            description_urgency,
        )
        probs = self.priority_model.predict_proba(X)[0]
        classes = list(self.priority_model.classes_)
        best_idx = int(np.argmax(probs))
        suggested_priority = str(classes[best_idx])
        confidence = float(probs[best_idx])

        importances = getattr(self.priority_model, "feature_importances_", [1 / 7] * 7)
        factors = sorted(
            [
                {
                    "factor": label,
                    "value": round(float(val), 3),
                    "importance": round(float(imp), 3),
                }
                for label, val, imp in zip(FEATURE_LABELS, X[0], importances)
            ],
            key=lambda x: x["importance"] * max(x["value"], 0.1),
            reverse=True,
        )[:4]

        return {
            "suggested_priority": suggested_priority,
            "confidence": round(confidence, 4),
            "class_probabilities": {str(c): round(float(p), 4) for c, p in zip(classes, probs)},
            "contributing_factors": factors,
            "model_version": self.metrics.get("priority_model", {}).get("version", "1.0.0"),
            "is_synthetic_bootstrap": self.metrics.get("is_synthetic_bootstrap", True),
        }

    def estimate_resolution_time(
        self,
        category_name: str,
        severity_score: float = 0.5,
        ai_confidence: float = 0.0,
        confirmations_count: int = 0,
        support_count: int = 0,
        recurring_area_count: int = 0,
        description_urgency: float = 0.5,
    ) -> Dict[str, Any]:
        X = self._build_features(
            category_name,
            severity_score,
            ai_confidence,
            confirmations_count,
            support_count,
            recurring_area_count,
            description_urgency,
        )
        pred_hours = float(self.eta_model.predict(X)[0])
        mae = float(self.metrics.get("resolution_eta_model", {}).get("test_mae_hours", 12.0))
        low_hours = max(4.0, round(pred_hours - mae, 1))
        high_hours = round(pred_hours + mae, 1)

        return {
            "estimated_hours": round(pred_hours, 1),
            "uncertainty_range_hours": [low_hours, high_hours],
            "uncertainty_label": f"{low_hours:.0f}–{high_hours:.0f} hours",
            "model_version": self.metrics.get("resolution_eta_model", {}).get("version", "1.0.0"),
            "disclaimer": "Estimated from historical/bootstrap patterns with uncertainty; not an official department SLA deadline.",
        }

    @staticmethod
    def detect_hotspots(points: List[Dict[str, Any]], eps_km: float = 0.45, min_samples: int = 2) -> List[Dict[str, Any]]:
        """Identify geospatial complaint clusters using DBSCAN with Haversine radians metric."""
        if len(points) < min_samples:
            return []

        coords_rad = np.radians([[p["latitude"], p["longitude"]] for p in points])
        eps_rad = eps_km / 6371.0
        clustering = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine").fit(coords_rad)

        clusters: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for idx, label in enumerate(clustering.labels_):
            if label != -1:
                clusters[int(label)].append(points[idx])

        hotspots: List[Dict[str, Any]] = []
        for cluster_id, items in clusters.items():
            center_lat = float(np.mean([i["latitude"] for i in items]))
            center_lng = float(np.mean([i["longitude"] for i in items]))
            top_cat = Counter(i.get("category", "General") for i in items).most_common(1)[0][0]
            wards = [i.get("ward_area") for i in items if i.get("ward_area")]
            ward_label = Counter(wards).most_common(1)[0][0] if wards else "Local Cluster"
            hotspots.append(
                {
                    "cluster_id": cluster_id,
                    "ward_area": ward_label,
                    "center_latitude": round(center_lat, 6),
                    "center_longitude": round(center_lng, 6),
                    "issue_count": len(items),
                    "top_category": top_cat,
                    "intensity": "CRITICAL" if len(items) >= 5 else "HIGH" if len(items) >= 3 else "MODERATE",
                }
            )
        hotspots.sort(key=lambda h: h["issue_count"], reverse=True)
        return hotspots

    @staticmethod
    def predict_recurring_areas(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify ward+category combinations where problems repeatedly occur."""
        grouped: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
        for r in records:
            ward = r.get("ward_area") or "Unspecified Zone"
            cat = r.get("category") or "Other"
            grouped[(ward, cat)].append(r)

        recurring: List[Dict[str, Any]] = []
        for (ward, cat), items in grouped.items():
            if len(items) >= 2:
                resolved_cnt = sum(1 for i in items if i.get("status") in {"RESOLVED", "CLOSED"})
                recurrence_risk = min(0.95, 0.35 + 0.15 * len(items))
                recurring.append(
                    {
                        "ward_area": ward,
                        "category": cat,
                        "historical_count": len(items),
                        "resolved_count": resolved_cnt,
                        "recurrence_risk_score": round(recurrence_risk, 3),
                        "recommendation": f"Schedule preventive inspection for {cat} in {ward}.",
                    }
                )
        recurring.sort(key=lambda x: x["historical_count"], reverse=True)
        return recurring[:10]

    @staticmethod
    def forecast_trends(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze historical monthly category counts and project direction (increasing/stable/decreasing)."""
        by_cat_month: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        months_set = set()
        for r in records:
            created = r.get("created_at")
            if isinstance(created, str):
                month_key = created[:7]
            elif isinstance(created, datetime):
                month_key = created.strftime("%Y-%m")
            else:
                continue
            months_set.add(month_key)
            cat = r.get("category") or "Other"
            by_cat_month[cat][month_key] += 1

        sorted_months = sorted(months_set)
        forecasts: List[Dict[str, Any]] = []
        for cat, month_counts in by_cat_month.items():
            counts = [month_counts.get(m, 0) for m in sorted_months]
            total = sum(counts)
            if len(counts) >= 2:
                x = np.arange(len(counts), dtype=float)
                slope = float(np.polyfit(x, np.array(counts, dtype=float), 1)[0])
            else:
                slope = 0.0
            direction = "INCREASING" if slope > 0.25 else "DECREASING" if slope < -0.25 else "STABLE"
            projected_next = max(0, int(round((counts[-1] if counts else 0) + slope)))
            forecasts.append(
                {
                    "category": cat,
                    "total_observed": total,
                    "monthly_series": [{"month": m, "count": c} for m, c in zip(sorted_months, counts)],
                    "slope": round(slope, 3),
                    "direction": direction,
                    "projected_next_month": projected_next,
                }
            )
        forecasts.sort(key=lambda f: f["total_observed"], reverse=True)
        return forecasts
