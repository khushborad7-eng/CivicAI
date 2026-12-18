"""Scikit-learn Training & Evaluation Pipeline for CivicAI Priority & Resolution ETA Models, plus YOLO Training CLI."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

CATEGORY_RISK_WEIGHTS = {
    "Unsafe Public Spaces": 0.92,
    "Water Leakage & Drainage": 0.80,
    "Road Damage": 0.78,
    "Broken Streetlights": 0.65,
    "Damaged Public Infrastructure": 0.62,
    "Overflowing Dustbins": 0.55,
    "Garbage & Sanitation": 0.50,
}

PRIORITY_LABELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


def generate_synthetic_bootstrap_dataset(n_samples: int = 600, seed: int = 42) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate clearly labeled synthetic bootstrap training data (kept separate from real DB records).

    Features:
    [category_risk, severity_score, ai_confidence, confirmations_norm, support_norm, recurring_area_count, desc_urgency]
    """
    rng = np.random.default_rng(seed)
    cat_risks = rng.choice(list(CATEGORY_RISK_WEIGHTS.values()), size=n_samples)
    severity = np.clip(rng.normal(0.55, 0.22, size=n_samples), 0.1, 1.0)
    ai_conf = np.clip(rng.normal(0.72, 0.18, size=n_samples), 0.0, 1.0)
    confirmations = rng.integers(0, 25, size=n_samples)
    supports = rng.integers(0, 40, size=n_samples)
    recurring = rng.integers(0, 6, size=n_samples)
    desc_urgency = np.clip(rng.normal(0.5, 0.25, size=n_samples), 0.0, 1.0)

    X = np.column_stack([
        cat_risks,
        severity,
        ai_conf,
        np.minimum(confirmations / 20.0, 1.0),
        np.minimum(supports / 30.0, 1.0),
        np.minimum(recurring / 5.0, 1.0),
        desc_urgency,
    ])

    composite = (
        0.28 * X[:, 0]
        + 0.26 * X[:, 1]
        + 0.10 * X[:, 2]
        + 0.14 * X[:, 3]
        + 0.07 * X[:, 4]
        + 0.07 * X[:, 5]
        + 0.08 * X[:, 6]
        + rng.normal(0, 0.035, size=n_samples)
    )

    y_priority = np.where(
        composite >= 0.72,
        "CRITICAL",
        np.where(composite >= 0.56, "HIGH", np.where(composite >= 0.40, "MEDIUM", "LOW")),
    )

    # Resolution time in hours: higher category risk + lower confirmations/resources = varied duration
    base_hours = (
        20.0
        + 75.0 * (1.0 - X[:, 3]) * 0.45
        + 60.0 * X[:, 0]
        + 25.0 * X[:, 1]
        - 12.0 * X[:, 5]
        + rng.normal(0, 6.0, size=n_samples)
    )
    y_eta_hours = np.clip(base_hours, 6.0, 240.0)
    return X, y_priority, y_eta_hours


def train_and_evaluate(artifacts_dir: Path) -> Dict[str, Any]:
    """Train priority classifier & resolution ETA regressor with proper train/test split and save artifacts."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    X, y_priority, y_eta = generate_synthetic_bootstrap_dataset()

    X_train, X_test, yp_train, yp_test, ye_train, ye_test = train_test_split(
        X, y_priority, y_eta, test_size=0.2, random_state=42, stratify=y_priority
    )

    priority_clf = RandomForestClassifier(n_estimators=120, max_depth=8, random_state=42)
    priority_clf.fit(X_train, yp_train)
    yp_pred = priority_clf.predict(X_test)

    eta_reg = GradientBoostingRegressor(n_estimators=120, max_depth=4, random_state=42)
    eta_reg.fit(X_train, ye_train)
    ye_pred = eta_reg.predict(X_test)

    metrics = {
        "dataset_type": "synthetic_bootstrap_v1",
        "is_synthetic_bootstrap": True,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "priority_model": {
            "algorithm": "RandomForestClassifier",
            "version": "1.0.0",
            "test_accuracy": round(float(accuracy_score(yp_test, yp_pred)), 4),
            "test_f1_macro": round(float(f1_score(yp_test, yp_pred, average="macro")), 4),
            "feature_names": [
                "category_risk",
                "severity_score",
                "ai_confidence",
                "confirmations_norm",
                "support_norm",
                "recurring_area_norm",
                "description_urgency",
            ],
        },
        "resolution_eta_model": {
            "algorithm": "GradientBoostingRegressor",
            "version": "1.0.0",
            "test_mae_hours": round(float(mean_absolute_error(ye_test, ye_pred)), 2),
            "test_r2": round(float(r2_score(ye_test, ye_pred)), 4),
        },
    }

    joblib.dump(priority_clf, artifacts_dir / "priority_model.joblib")
    joblib.dump(eta_reg, artifacts_dir / "resolution_eta_model.joblib")
    with open(artifacts_dir / "model_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


def build_yolo_training_config(output_yaml_path: Path) -> Path:
    """Write a ready-to-run Ultralytics YOLOv8 dataset YAML template for civic object detection."""
    output_yaml_path.parent.mkdir(parents=True, exist_ok=True)
    yaml_content = """# CivicAI YOLOv8 Civic Infrastructure Dataset Config
path: ./datasets/civic_issues
train: images/train
val: images/val
test: images/test

names:
  0: pothole
  1: garbage
  2: overflowing_dustbin
  3: road_damage
  4: water_accumulation
  5: damaged_infrastructure
"""
    output_yaml_path.write_text(yaml_content, encoding="utf-8")
    return output_yaml_path


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1] / "artifacts"
    summary = train_and_evaluate(base)
    build_yolo_training_config(Path(__file__).resolve().parent / "civic_yolo_dataset.yaml")
    print(json.dumps(summary, indent=2))
