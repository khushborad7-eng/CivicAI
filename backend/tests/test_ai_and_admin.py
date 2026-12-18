"""Additional unit and API tests for AI engines, moderation, point reversal, and preferences."""

import tempfile
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

from ai_models.duplicate_detection.engine import CandidateIssue, DuplicateDetectionEngine
from ai_models.image_detection.detector import CivicImageDetector
from ai_models.nlp.analyzer import CivicNLPAnalyzer
from ai_models.prediction.predictor import CivicPredictiveEngine


def test_ai_modules_directly():
    # 1. Image detector honest demo fallback
    with tempfile.TemporaryDirectory() as tmpdir:
        img_path = Path(tmpdir) / "road.jpg"
        ann_path = Path(tmpdir) / "road_ann.jpg"
        Image.new("RGB", (200, 150), color=(45, 45, 50)).save(img_path)

        detector = CivicImageDetector(weights_path="/nonexistent/weights.pt", allow_demo_fallback=True)
        res = detector.detect(str(img_path), annotated_output_path=str(ann_path))
        assert res.is_demo_fallback is True
        assert "AI Demo Mode" in res.mode_notice
        assert len(res.detections) >= 1
        assert ann_path.is_file()

    # 2. Multilingual NLP (en, hi, gu)
    nlp = CivicNLPAnalyzer()
    hi_out = nlp.analyze("सड़क पर बड़ा गड्ढा है दुर्घटना का खतरा है", language_hint="hi")
    assert hi_out.language == "hi"
    assert hi_out.category == "Road Damage"

    # 3. Duplicate engine
    dup = DuplicateDetectionEngine()
    cand = CandidateIssue(
        id="id-1",
        reference_code="CIV-1",
        title="Broken streetlight near park",
        description="Streetlight not working near park gate",
        category_id="cat-1",
        category_name="Broken Streetlights",
        status="SUBMITTED",
        latitude=23.030,
        longitude=72.530,
        created_at=datetime.now(timezone.utc),
    )
    matches = dup.find_duplicates(
        title="Streetlight broken outside park",
        description="Dark road because streetlight not working near park",
        category_id="cat-1",
        latitude=23.0305,
        longitude=72.5305,
        candidates=[cand],
    )
    assert len(matches) == 1
    assert matches[0].overall_score > 0.42

    # 4. Predictive engine hotspots & trends
    pred = CivicPredictiveEngine()
    hotspots = pred.detect_hotspots(
        [
            {"latitude": 23.037, "longitude": 72.561, "category": "Road Damage", "ward_area": "Navrangpura"},
            {"latitude": 23.0372, "longitude": 72.5615, "category": "Road Damage", "ward_area": "Navrangpura"},
        ]
    )
    assert len(hotspots) == 1
    assert hotspots[0]["ward_area"] == "Navrangpura"


def test_moderation_duplicate_linking_and_point_reversal(client):
    # Register a fresh citizen so this test is order-independent
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "citizen_adv@example.com",
            "username": "citizen_adv",
            "password": "Password@123",
            "full_name": "Citizen Adv",
            "city": "Ahmedabad",
            "ward_area": "Bodakdev",
            "preferred_language": "en",
        },
    )
    c1_tok = client.post("/api/v1/auth/login", json={"email_or_username": "citizen_adv@example.com", "password": "Password@123"}).json()["access_token"]
    mod_tok = client.post("/api/v1/auth/login", json={"email_or_username": "mod@example.com", "password": "TestPass@123"}).json()["access_token"]
    adm_tok = client.post("/api/v1/auth/login", json={"email_or_username": "admin@example.com", "password": "TestPass@123"}).json()["access_token"]

    h_c1 = {"Authorization": f"Bearer {c1_tok}"}
    h_mod = {"Authorization": f"Bearer {mod_tok}"}
    h_adm = {"Authorization": f"Bearer {adm_tok}"}

    cat_id = client.get("/api/v1/categories").json()[0]["id"]

    # Create two issues and link one as duplicate
    i1 = client.post(
        "/api/v1/issues",
        headers=h_c1,
        json={
            "title": "Waterlogging on SG Highway service lane",
            "description": "Blocked drain causing water accumulation on service road.",
            "category_id": cat_id,
            "location": {"latitude": 23.04, "longitude": 72.51, "address": "SG Highway", "ward_area": "Bodakdev", "city": "Ahmedabad"},
        },
    ).json()
    i2 = client.post(
        "/api/v1/issues",
        headers=h_c1,
        json={
            "title": "Service lane flooded near SG Highway",
            "description": "Drainage overflow near SG Highway service lane.",
            "category_id": cat_id,
            "location": {"latitude": 23.0402, "longitude": 72.5102, "address": "SG Highway", "ward_area": "Bodakdev", "city": "Ahmedabad"},
        },
    ).json()

    link_res = client.post(
        "/api/v1/admin/duplicates/link",
        headers=h_mod,
        json={"source_issue_id": i2["id"], "target_issue_id": i1["id"], "notes": "Same drainage block"},
    )
    assert link_res.status_code == 200
    assert client.get(f"/api/v1/issues/{i2['id']}").json()["status"] == "DUPLICATE_LINKED"

    # Reverse points of one transaction
    gam = client.get("/api/v1/gamification/me", headers=h_c1).json()
    tx_id = gam["recent_transactions"][0]["id"]
    rev = client.post(f"/api/v1/gamification/reverse/{tx_id}?reason=Duplicate%20submission", headers=h_adm)
    assert rev.status_code == 200

    # Notification preferences update
    pref_res = client.put("/api/v1/notifications/preferences", headers=h_c1, json={"email_enabled": False, "issue_updates": True})
    assert pref_res.status_code == 200

    # Generative AI report assist & admin insights
    assist = client.post(
        "/api/v1/ai/generative/report-assist",
        headers=h_c1,
        json={"title": "Pothole outside gate", "description": "Deep pothole damaging vehicles", "language": "en"},
    )
    assert assist.status_code == 200
    assert assist.json()["requires_human_confirmation"] is True

    adm_ai = client.post(
        "/api/v1/ai/generative/admin-insights",
        headers=h_adm,
        json={"question": "Summarize top categories and hotspots"},
    )
    assert adm_ai.status_code == 200
    assert "Executive Summary" in adm_ai.json()["answer"] or len(adm_ai.json()["answer"]) > 20
