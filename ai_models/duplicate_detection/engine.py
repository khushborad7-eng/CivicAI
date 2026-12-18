"""Duplicate Issue Detection Engine using Sentence Transformers (when installed) + TF-IDF & Geo/Time Fusion."""

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two coordinates in meters."""
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


@dataclass
class CandidateIssue:
    id: str
    reference_code: str
    title: str
    description: str
    category_id: str
    category_name: str
    status: str
    latitude: float
    longitude: float
    created_at: datetime


@dataclass
class DuplicateMatch:
    issue_id: str
    reference_code: str
    title: str
    status: str
    category_name: str
    overall_score: float
    text_similarity: float
    category_similarity: float
    geo_distance_meters: float
    time_diff_hours: float
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "issue_id": self.issue_id,
            "reference_code": self.reference_code,
            "title": self.title,
            "status": self.status,
            "category_name": self.category_name,
            "overall_score": round(self.overall_score, 4),
            "text_similarity": round(self.text_similarity, 4),
            "category_similarity": round(self.category_similarity, 4),
            "geo_distance_meters": round(self.geo_distance_meters, 1),
            "time_diff_hours": round(self.time_diff_hours, 2),
            "reason": self.reason,
        }


class DuplicateDetectionEngine:
    """Scores potential duplicate civic reports across text semantics, category, distance, and recency."""

    def __init__(self, embedding_model_name: str = "all-MiniLM-L6-v2") -> None:
        self.embedding_model_name = embedding_model_name
        self._st_model = None
        self._try_load_sentence_transformer()

    def _try_load_sentence_transformer(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._st_model = SentenceTransformer(self.embedding_model_name)
        except Exception:
            self._st_model = None

    def _compute_text_similarities(self, query_text: str, candidate_texts: List[str]) -> List[float]:
        if not candidate_texts:
            return []
        if self._st_model is not None:
            try:
                q_emb = self._st_model.encode([query_text], normalize_embeddings=True)
                c_embs = self._st_model.encode(candidate_texts, normalize_embeddings=True)
                sims = np.dot(c_embs, q_emb[0]).tolist()
                return [max(0.0, float(s)) for s in sims]
            except Exception:
                pass

        # Fallback: Scikit-learn TF-IDF cosine similarity (1-2 grams)
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        try:
            matrix = vectorizer.fit_transform([query_text] + candidate_texts)
            sims = cosine_similarity(matrix[0:1], matrix[1:])[0]
            return [max(0.0, float(s)) for s in sims]
        except ValueError:
            return [0.0 for _ in candidate_texts]

    def find_duplicates(
        self,
        title: str,
        description: str,
        category_id: str,
        latitude: float,
        longitude: float,
        candidates: List[CandidateIssue],
        max_distance_meters: float = 500.0,
        min_score: float = 0.42,
        now: Optional[datetime] = None,
    ) -> List[DuplicateMatch]:
        if not candidates:
            return []

        ref_time = now or datetime.now(timezone.utc)
        nearby: List[tuple] = []
        for cand in candidates:
            dist = haversine_meters(latitude, longitude, cand.latitude, cand.longitude)
            if dist <= max_distance_meters:
                nearby.append((cand, dist))

        if not nearby:
            return []

        query_text = f"{title}. {description}".strip()
        cand_texts = [f"{c.title}. {c.description}".strip() for c, _ in nearby]
        text_sims = self._compute_text_similarities(query_text, cand_texts)

        matches: List[DuplicateMatch] = []
        for (cand, dist), txt_sim in zip(nearby, text_sims):
            cat_sim = 1.0 if cand.category_id == category_id else 0.15
            geo_sim = max(0.0, 1.0 - (dist / max_distance_meters))
            cand_time = cand.created_at
            if cand_time.tzinfo is None:
                cand_time = cand_time.replace(tzinfo=timezone.utc)
            hours_diff = abs((ref_time - cand_time).total_seconds()) / 3600.0
            time_sim = math.exp(-hours_diff / (24.0 * 14.0))  # 14-day decay

            overall = 0.45 * txt_sim + 0.25 * geo_sim + 0.20 * cat_sim + 0.10 * time_sim
            if overall >= min_score or (dist <= 120.0 and txt_sim >= 0.35 and cat_sim == 1.0):
                reasons = []
                if dist <= 150:
                    reasons.append(f"within {int(dist)}m")
                if cat_sim == 1.0:
                    reasons.append("same category")
                if txt_sim >= 0.35:
                    reasons.append(f"{int(txt_sim * 100)}% text match")
                matches.append(
                    DuplicateMatch(
                        issue_id=cand.id,
                        reference_code=cand.reference_code,
                        title=cand.title,
                        status=cand.status,
                        category_name=cand.category_name,
                        overall_score=overall,
                        text_similarity=txt_sim,
                        category_similarity=cat_sim,
                        geo_distance_meters=dist,
                        time_diff_hours=hours_diff,
                        reason=", ".join(reasons) if reasons else "nearby & similar description",
                    )
                )

        matches.sort(key=lambda m: m.overall_score, reverse=True)
        return matches[:5]
