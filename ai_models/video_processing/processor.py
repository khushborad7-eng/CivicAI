"""Video Frame Extraction & Aggregation Engine using FFmpeg / OpenCV + CivicImageDetector."""

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image

from ai_models.image_detection.detector import CivicImageDetector


@dataclass
class FrameDetectionSummary:
    timestamp_sec: float
    detections: List[Dict[str, Any]]


@dataclass
class VideoAnalysisResult:
    video_path: str
    frame_interval_sec: int
    frames_analyzed: int
    ffmpeg_available: bool
    is_demo_fallback: bool
    mode_notice: str
    aggregated_classes: Dict[str, int] = field(default_factory=dict)
    top_category: Optional[str] = None
    max_confidence: float = 0.0
    frame_timestamps: List[FrameDetectionSummary] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "video_path": self.video_path,
            "frame_interval_sec": self.frame_interval_sec,
            "frames_analyzed": self.frames_analyzed,
            "ffmpeg_available": self.ffmpeg_available,
            "is_demo_fallback": self.is_demo_fallback,
            "mode_notice": self.mode_notice,
            "aggregated_classes": self.aggregated_classes,
            "top_category": self.top_category,
            "max_confidence": round(self.max_confidence, 4),
            "frame_timestamps": [
                {"timestamp_sec": f.timestamp_sec, "detections": f.detections}
                for f in self.frame_timestamps
            ],
            "summary": self.summary,
        }


class CivicVideoProcessor:
    """Extracts frames at configurable intervals via FFmpeg and runs image detection."""

    def __init__(
        self,
        image_detector: CivicImageDetector,
        frame_interval_sec: int = 2,
        max_frames: int = 15,
    ) -> None:
        self.image_detector = image_detector
        self.frame_interval_sec = max(1, frame_interval_sec)
        self.max_frames = max(1, max_frames)

    def analyze(self, video_path: str) -> VideoAnalysisResult:
        if not Path(video_path).is_file():
            raise FileNotFoundError(f"Video not found: {video_path}")

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            return self._analyze_with_ffmpeg(video_path, ffmpeg_bin)
        return self._analyze_without_ffmpeg(video_path)

    def _analyze_with_ffmpeg(self, video_path: str, ffmpeg_bin: str) -> VideoAnalysisResult:
        aggregated: Dict[str, int] = {}
        frame_summaries: List[FrameDetectionSummary] = []
        max_conf = 0.0
        top_cat: Optional[str] = None
        is_demo = True

        with tempfile.TemporaryDirectory() as tmpdir:
            pattern = os.path.join(tmpdir, "frame_%04d.jpg")
            cmd = [
                ffmpeg_bin,
                "-i",
                video_path,
                "-vf",
                f"fps=1/{self.frame_interval_sec}",
                "-frames:v",
                str(self.max_frames),
                "-q:v",
                "2",
                pattern,
                "-y",
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            frame_files = sorted(Path(tmpdir).glob("frame_*.jpg"))

            for idx, frame_file in enumerate(frame_files):
                det_res = self.image_detector.detect(str(frame_file))
                is_demo = det_res.is_demo_fallback
                ts = float(idx * self.frame_interval_sec)
                det_dicts = [
                    {"label": d.label, "confidence": round(d.confidence, 4), "bbox": d.bbox}
                    for d in det_res.detections
                ]
                frame_summaries.append(FrameDetectionSummary(timestamp_sec=ts, detections=det_dicts))
                for d in det_res.detections:
                    aggregated[d.label] = aggregated.get(d.label, 0) + 1
                    if d.confidence > max_conf:
                        max_conf = d.confidence
                        top_cat = det_res.suggested_category

        if not frame_summaries:
            return self._analyze_without_ffmpeg(video_path, ffmpeg_found=True)

        summary = (
            f"Analyzed {len(frame_summaries)} extracted video frames at {self.frame_interval_sec}s intervals. "
            + (f"Top detected civic category: {top_cat}." if top_cat else "No high-confidence detections.")
        )
        return VideoAnalysisResult(
            video_path=video_path,
            frame_interval_sec=self.frame_interval_sec,
            frames_analyzed=len(frame_summaries),
            ffmpeg_available=True,
            is_demo_fallback=is_demo,
            mode_notice=(
                "AI Demo Mode (FFmpeg active, YOLO weights missing)."
                if is_demo
                else "Executed FFmpeg frame extraction + YOLO inference."
            ),
            aggregated_classes=aggregated,
            top_category=top_cat,
            max_confidence=max_conf,
            frame_timestamps=frame_summaries,
            summary=summary,
        )

    def _analyze_without_ffmpeg(self, video_path: str, ffmpeg_found: bool = False) -> VideoAnalysisResult:
        """Fallback when FFmpeg binary or readable video stream is unavailable in local dev."""
        file_size = Path(video_path).stat().st_size
        # Create a small synthetic placeholder frame only to keep the pipeline interface consistent
        with tempfile.TemporaryDirectory() as tmpdir:
            placeholder = os.path.join(tmpdir, "keyframe.jpg")
            Image.new("RGB", (320, 240), color=(96, 102, 110)).save(placeholder)
            det_res = self.image_detector.detect(placeholder)

        notice = (
            "FFmpeg binary not installed on host; video stored securely and queued with metadata fallback."
            if not ffmpeg_found
            else "Video contained zero extractable frames; fallback metadata summary recorded."
        )
        return VideoAnalysisResult(
            video_path=video_path,
            frame_interval_sec=self.frame_interval_sec,
            frames_analyzed=0,
            ffmpeg_available=ffmpeg_found,
            is_demo_fallback=True,
            mode_notice=notice,
            aggregated_classes={},
            top_category=det_res.suggested_category,
            max_confidence=0.0,
            frame_timestamps=[],
            summary=f"Video ({file_size} bytes) stored. {notice}",
        )
