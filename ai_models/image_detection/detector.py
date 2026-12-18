"""Computer Vision Image Detection Engine using Ultralytics YOLO + OpenCV with honest Demo Mode fallback."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image, ImageDraw

CIVIC_CLASS_MAP: Dict[int, str] = {
    0: "pothole",
    1: "garbage",
    2: "overflowing_dustbin",
    3: "road_damage",
    4: "water_accumulation",
    5: "damaged_infrastructure",
}

CATEGORY_SUGGESTION_MAP: Dict[str, str] = {
    "pothole": "Road Damage",
    "road_damage": "Road Damage",
    "garbage": "Garbage & Sanitation",
    "overflowing_dustbin": "Overflowing Dustbins",
    "water_accumulation": "Water Leakage & Drainage",
    "damaged_infrastructure": "Damaged Public Infrastructure",
}


@dataclass
class DetectionBox:
    label: str
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2]


@dataclass
class ImageDetectionResult:
    model_name: str
    model_version: str
    is_demo_fallback: bool
    mode_notice: str
    device: str
    width: int
    height: int
    detections: List[DetectionBox] = field(default_factory=list)
    suggested_category: Optional[str] = None
    top_confidence: float = 0.0
    annotated_path: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name,
            "model_version": self.model_version,
            "is_demo_fallback": self.is_demo_fallback,
            "mode_notice": self.mode_notice,
            "device": self.device,
            "width": self.width,
            "height": self.height,
            "detections": [
                {"label": d.label, "confidence": round(d.confidence, 4), "bbox": d.bbox}
                for d in self.detections
            ],
            "suggested_category": self.suggested_category,
            "top_confidence": round(self.top_confidence, 4),
            "annotated_path": self.annotated_path,
        }


class CivicImageDetector:
    """Modular YOLO image detector with explicit fallback when weights/libraries are unavailable."""

    def __init__(
        self,
        weights_path: str,
        confidence_threshold: float = 0.35,
        device: str = "cpu",
        allow_demo_fallback: bool = True,
    ) -> None:
        self.weights_path = weights_path
        self.confidence_threshold = confidence_threshold
        self.device = device
        self.allow_demo_fallback = allow_demo_fallback
        self._model = None
        self._weights_loaded = False
        self.model_version = "yolov8-civic-v1.0"
        self._try_load_model()

    def _try_load_model(self) -> None:
        if not self.weights_path or not Path(self.weights_path).is_file():
            self._weights_loaded = False
            return
        try:
            from ultralytics import YOLO  # type: ignore

            self._model = YOLO(self.weights_path)
            self._weights_loaded = True
        except Exception:
            self._model = None
            self._weights_loaded = False

    def detect(self, image_path: str, annotated_output_path: Optional[str] = None) -> ImageDetectionResult:
        path = Path(image_path)
        if not path.is_file():
            raise FileNotFoundError(f"Image not found: {image_path}")

        with Image.open(path) as img:
            rgb_img = img.convert("RGB")
            width, height = rgb_img.size

            if self._weights_loaded and self._model is not None:
                return self._run_yolo(rgb_img, str(path), width, height, annotated_output_path)

            if not self.allow_demo_fallback:
                raise RuntimeError("Configured YOLO model weights are unavailable and demo fallback is disabled.")

            return self._run_demo_inspection(rgb_img, width, height, annotated_output_path)

    def _run_yolo(
        self,
        rgb_img: Image.Image,
        image_path: str,
        width: int,
        height: int,
        annotated_output_path: Optional[str],
    ) -> ImageDetectionResult:
        results = self._model.predict(
            source=image_path,
            conf=self.confidence_threshold,
            device=self.device,
            verbose=False,
        )
        detections: List[DetectionBox] = []
        if results:
            res = results[0]
            names = getattr(res, "names", CIVIC_CLASS_MAP)
            for box in getattr(res, "boxes", []):
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                xyxy = [round(float(v), 2) for v in box.xyxy[0].tolist()]
                label = str(names.get(cls_id, CIVIC_CLASS_MAP.get(cls_id, "damaged_infrastructure")))
                detections.append(DetectionBox(label=label, confidence=conf, bbox=xyxy))

        annotated_path = self._draw_annotations(rgb_img, detections, annotated_output_path, is_demo=False)
        top = max(detections, key=lambda d: d.confidence) if detections else None
        return ImageDetectionResult(
            model_name="ultralytics-yolo",
            model_version=self.model_version,
            is_demo_fallback=False,
            mode_notice="Executed inference using configured YOLO weights.",
            device=self.device,
            width=width,
            height=height,
            detections=detections,
            suggested_category=CATEGORY_SUGGESTION_MAP.get(top.label) if top else None,
            top_confidence=top.confidence if top else 0.0,
            annotated_path=annotated_path,
        )

    def _run_demo_inspection(
        self,
        rgb_img: Image.Image,
        width: int,
        height: int,
        annotated_output_path: Optional[str],
    ) -> ImageDetectionResult:
        """Visual-feature-based demo heuristic when trained YOLO weights are not installed.

        Clearly marks is_demo_fallback=True so callers never confuse heuristic demo output
        with trained object-detection accuracy.
        """
        arr = np.asarray(rgb_img.resize((128, 128)), dtype=np.float32) / 255.0
        mean_r, mean_g, mean_b = arr[:, :, 0].mean(), arr[:, :, 1].mean(), arr[:, :, 2].mean()
        luminance_std = float(arr.mean(axis=2).std())

        # Simple deterministic visual cue heuristic for demo mode
        if mean_b > mean_r + 0.08 and mean_b > 0.42:
            label = "water_accumulation"
            conf = 0.62
        elif mean_g > mean_r and mean_g > mean_b and luminance_std > 0.22:
            label = "garbage"
            conf = 0.58
        elif luminance_std < 0.16 and mean_r < 0.42:
            label = "pothole"
            conf = 0.64
        else:
            label = "road_damage"
            conf = 0.55

        bbox = [
            round(width * 0.2, 2),
            round(height * 0.25, 2),
            round(width * 0.8, 2),
            round(height * 0.78, 2),
        ]
        detections = [DetectionBox(label=label, confidence=conf, bbox=bbox)]
        annotated_path = self._draw_annotations(rgb_img, detections, annotated_output_path, is_demo=True)

        return ImageDetectionResult(
            model_name="civic-cv-demo-fallback",
            model_version="demo-heuristic-v1",
            is_demo_fallback=True,
            mode_notice=(
                "AI Demo Mode: Trained YOLO weights not found at configured path "
                f"({self.weights_path}). Returning visual heuristic preview only."
            ),
            device="cpu",
            width=width,
            height=height,
            detections=detections,
            suggested_category=CATEGORY_SUGGESTION_MAP.get(label),
            top_confidence=conf,
            annotated_path=annotated_path,
        )

    @staticmethod
    def _draw_annotations(
        rgb_img: Image.Image,
        detections: List[DetectionBox],
        output_path: Optional[str],
        is_demo: bool,
    ) -> Optional[str]:
        if not output_path:
            return None
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        canvas = rgb_img.copy()
        draw = ImageDraw.Draw(canvas)
        color = (245, 158, 11) if is_demo else (37, 99, 235)
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
            prefix = "[DEMO] " if is_demo else ""
            draw.text((x1 + 4, max(4, y1 - 14)), f"{prefix}{det.label} ({det.confidence:.2f})", fill=color)
        canvas.save(output_path)
        return output_path
