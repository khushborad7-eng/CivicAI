"""Multilingual Civic NLP Engine (English, Hindi, Gujarati) using Scikit-learn TF-IDF + optional Transformers."""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


# Curated multilingual civic training corpus for real Scikit-learn classification (en, hi, gu)
TRAINING_SAMPLES: List[Tuple[str, str, str]] = [
    # (text, category, department)
    ("Large pothole on main road damaging cars and bikes near junction", "Road Damage", "Road Maintenance"),
    ("Road surface broken cracked asphalt highway street bump danger accidents", "Road Damage", "Road Maintenance"),
    ("सड़क पर बड़ा गड्ढा है वाहन निकलने में परेशानी दुर्घटना खतरा", "Road Damage", "Road Maintenance"),
    ("રસ્તા પર મોટો ખાડો છે વાહનોને અવરજવરમાં તકલીફ પડે છે અકસ્માતનું જોખમ", "Road Damage", "Road Maintenance"),
    ("Garbage pile overflowing trash waste foul smell near residential gate", "Garbage & Sanitation", "Solid Waste Management"),
    ("Unhygienic sanitation littering plastic garbage dump stray animals", "Garbage & Sanitation", "Solid Waste Management"),
    ("मोहल्ले के बाहर कचरा जमा है बदबू आ रही है सफाई नहीं हुई", "Garbage & Sanitation", "Solid Waste Management"),
    ("સોસાયટી પાસે કચરાનો ઢગલો છે દુર્ગંધ આવે છે સફાઈ કરાવો", "Garbage & Sanitation", "Solid Waste Management"),
    ("Overflowing dustbin municipal bin full trash spilling onto sidewalk", "Overflowing Dustbins", "Solid Waste Management"),
    ("Public dustbin broken overflowing garbage bin street corner", "Overflowing Dustbins", "Solid Waste Management"),
    ("कूड़ेदान भरा हुआ है कचरा बाहर गिर रहा है", "Overflowing Dustbins", "Solid Waste Management"),
    ("કચરાપેટી છલકાઈ ગઈ છે કચરો બહાર ફેલાય છે", "Overflowing Dustbins", "Solid Waste Management"),
    ("Water pipeline leaking clean drinking water flooding street", "Water Leakage & Drainage", "Water & Drainage Department"),
    ("Blocked storm drain sewage waterlogging stagnation mosquito hazard", "Water Leakage & Drainage", "Water & Drainage Department"),
    ("पानी की पाइप लाइन फट गई है नाली जाम है जलभराव हो गया", "Water Leakage & Drainage", "Water & Drainage Department"),
    ("પાણીની પાઈપલાઈન લીકેજ છે ગટર ઉભરાય છે રસ્તા પર પાણી ભરાયું છે", "Water Leakage & Drainage", "Water & Drainage Department"),
    ("Streetlight not working dark road unsafe night electrical pole fault", "Broken Streetlights", "Street Lighting & Electrical"),
    ("Lamp post flickering broken street light dark alley safety issue", "Broken Streetlights", "Street Lighting & Electrical"),
    ("स्ट्रीट लाइट खराब है रात में अंधेरा रहता है सुरक्षा समस्या", "Broken Streetlights", "Street Lighting & Electrical"),
    ("સ્ટ્રીટ લાઈટ બંધ છે રાત્રે અંધારું રહે છે અસલામતી લાગે છે", "Broken Streetlights", "Street Lighting & Electrical"),
    ("Broken footpath railing damaged bus shelter bench park fence", "Damaged Public Infrastructure", "Public Works Department"),
    ("Collapsed boundary wall damaged traffic sign bridge guardrail", "Damaged Public Infrastructure", "Public Works Department"),
    ("फुटपाथ और सार्वजनिक बेंच टूटी हुई है मरम्मत की जरूरत है", "Damaged Public Infrastructure", "Public Works Department"),
    ("જાહેર બગીચાની બેન્ચ અને ફૂટપાથ તૂટી ગયેલ છે", "Damaged Public Infrastructure", "Public Works Department"),
    ("Unsafe dark intersection open manhole exposed electrical wires danger", "Unsafe Public Spaces", "Public Safety & Enforcement"),
    ("Open manhole without cover school crossing dangerous hazard", "Unsafe Public Spaces", "Public Safety & Enforcement"),
    ("खुला मैनहोल और बिजली के तार लटक रहे हैं खतरनाक स्थिति", "Unsafe Public Spaces", "Public Safety & Enforcement"),
    ("ખુલ્લી ગટર અને લટકતા વીજ વાયરથી જોખમ છે", "Unsafe Public Spaces", "Public Safety & Enforcement"),
]

CATEGORY_TO_DEPT: Dict[str, str] = {
    "Road Damage": "Road Maintenance",
    "Garbage & Sanitation": "Solid Waste Management",
    "Overflowing Dustbins": "Solid Waste Management",
    "Water Leakage & Drainage": "Water & Drainage Department",
    "Broken Streetlights": "Street Lighting & Electrical",
    "Damaged Public Infrastructure": "Public Works Department",
    "Unsafe Public Spaces": "Public Safety & Enforcement",
}

HIGH_SEVERITY_TERMS = {
    "accident", "accidents", "danger", "dangerous", "urgent", "emergency", "large", "huge",
    "deep", "burst", "flooding", "exposed", "open manhole", "children", "school", "hospital",
    "struggling", "hazard", "collapse", "दुर्घटना", "खतरनाक", "ખતરનાક", "અકસ્માત", "જોખમ",
}
MEDIUM_SEVERITY_TERMS = {
    "broken", "leaking", "overflowing", "blocked", "dark", "smell", "damaged", "blocked",
    "खराब", "बदबू", "લીકેજ", "તૂટી", "દુર્ગંધ",
}

STOPWORDS = {
    "the", "is", "are", "was", "were", "a", "an", "and", "or", "near", "our", "in", "on", "at",
    "to", "for", "of", "with", "it", "this", "that", "there", "has", "have", "may", "can",
    "very", "from", "by", "be", "not", "no", "cause", "struggling", "pass",
}


@dataclass
class NLPAnalysisOutput:
    language: str
    category: str
    confidence: float
    suggested_severity: str
    sentiment_score: float  # -1.0 (very negative/urgent) to +1.0
    keywords: List[str]
    summary: str
    suggested_department: str
    model_used: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "language": self.language,
            "category": self.category,
            "confidence": round(self.confidence, 4),
            "suggested_severity": self.suggested_severity,
            "sentiment_score": round(self.sentiment_score, 3),
            "keywords": self.keywords,
            "summary": self.summary,
            "suggested_department": self.suggested_department,
            "model_used": self.model_used,
        }


class CivicNLPAnalyzer:
    """Real Scikit-learn TF-IDF + LogisticRegression multilingual civic NLP analyzer."""

    def __init__(self, hf_model_name: Optional[str] = None) -> None:
        self.hf_model_name = hf_model_name
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), analyzer="word", token_pattern=r"(?u)\b\w+\b")
        texts = [item[0] for item in TRAINING_SAMPLES]
        labels = [item[1] for item in TRAINING_SAMPLES]
        X = self.vectorizer.fit_transform(texts)
        self.classifier = LogisticRegression(max_iter=500, C=2.5)
        self.classifier.fit(X, labels)

    @staticmethod
    def detect_language(text: str, hint: Optional[str] = None) -> str:
        if hint in {"en", "hi", "gu"}:
            # Verify script if non-Latin characters exist
            if any("\u0A80" <= ch <= "\u0AFF" for ch in text):
                return "gu"
            if any("\u0900" <= ch <= "\u097F" for ch in text):
                return "hi"
            return hint
        if any("\u0A80" <= ch <= "\u0AFF" for ch in text):
            return "gu"
        if any("\u0900" <= ch <= "\u097F" for ch in text):
            return "hi"
        return "en"

    def extract_keywords(self, text: str, max_keywords: int = 6) -> List[str]:
        tokens = re.findall(r"[\w\u0900-\u097F\u0A80-\u0AFF]{3,}", text.lower())
        filtered = [t for t in tokens if t not in STOPWORDS]
        if not filtered:
            return []
        vec = self.vectorizer.transform([text])
        feature_names = self.vectorizer.get_feature_names_out()
        scores = vec.toarray()[0]
        ranked_vocab = sorted(
            [(feature_names[i], scores[i]) for i in np.where(scores > 0)[0]],
            key=lambda x: x[1],
            reverse=True,
        )
        keywords: List[str] = [term for term, _ in ranked_vocab[:max_keywords]]
        for tok in filtered:
            if tok not in keywords and len(keywords) < max_keywords:
                keywords.append(tok)
        return keywords[:max_keywords]

    def estimate_severity_and_sentiment(self, text: str) -> Tuple[str, float]:
        lower = text.lower()
        high_hits = sum(1 for term in HIGH_SEVERITY_TERMS if term in lower)
        med_hits = sum(1 for term in MEDIUM_SEVERITY_TERMS if term in lower)
        if high_hits >= 2 or "open manhole" in lower or "accident" in lower:
            return "HIGH", round(max(-0.95, -0.55 - 0.12 * high_hits), 3)
        if high_hits == 1 or med_hits >= 2:
            return "HIGH" if high_hits == 1 else "MEDIUM", -0.55
        if med_hits == 1:
            return "MEDIUM", -0.35
        return "LOW", -0.15

    @staticmethod
    def build_summary(text: str, category: str, severity: str, language: str) -> str:
        clean = " ".join(text.strip().split())
        first_sentence = re.split(r"[.!?।]+", clean)[0].strip()
        if len(first_sentence) > 130:
            first_sentence = first_sentence[:127].rstrip() + "..."
        if language == "hi":
            return f"[{category} - {severity}] {first_sentence}"
        if language == "gu":
            return f"[{category} - {severity}] {first_sentence}"
        if not first_sentence:
            return f"{severity.title()}-severity {category.lower()} issue reported by community."
        return f"{first_sentence} (Classified as {category}, {severity.title()} severity)."

    def analyze(self, text: str, language_hint: Optional[str] = None) -> NLPAnalysisOutput:
        if not text or not text.strip():
            raise ValueError("Text for NLP analysis cannot be empty.")

        lang = self.detect_language(text, language_hint)
        X_query = self.vectorizer.transform([text])
        probs = self.classifier.predict_proba(X_query)[0]
        best_idx = int(np.argmax(probs))
        category = str(self.classifier.classes_[best_idx])
        confidence = float(probs[best_idx])

        severity, sentiment = self.estimate_severity_and_sentiment(text)
        keywords = self.extract_keywords(text)
        summary = self.build_summary(text, category, severity, lang)
        department = CATEGORY_TO_DEPT.get(category, "Public Works Department")

        return NLPAnalysisOutput(
            language=lang,
            category=category,
            confidence=confidence,
            suggested_severity=severity,
            sentiment_score=sentiment,
            keywords=keywords,
            summary=summary,
            suggested_department=department,
            model_used="sklearn-tfidf-logreg-multilingual-v1",
        )
