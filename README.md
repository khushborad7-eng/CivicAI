# CivicAI – Community Hero

**Intelligent Hyperlocal Problem Detection, Community Verification, and Resolution Platform**

CivicAI enables citizens, community moderators, municipal administrators, and department field staff to collaboratively identify, verify, prioritize, track, and resolve hyperlocal civic problems with AI assistance, geospatial intelligence, and anti-abuse gamification.

---

## Key Capabilities

1. **Four Role-Based Portals**:
   - **Citizen Portal**: Submit reports with drag-and-drop photos/videos, interactive Leaflet map pins, browser GPS, AI suggestions, duplicate checks, neighbor verification, follow/support, discussion comments, resolution feedback/reopen, points & badges.
   - **Community Moderator Portal**: Review pending/flagged issues, moderate flagged comments, inspect disputed verifications, and link duplicate issue records while preserving original citizen attribution.
   - **Administrator Portal**: Manage users & roles, departments, categories, assign issues to departments/staff, approve resolutions, inspect audit logs, export CSV/JSON reports, and query the Admin AI Copilot.
   - **Department & Resolution Staff Portal**: View assigned tasks, generate AI work instructions, update progress notes, and upload mandatory before/after photographic evidence prior to marking issues resolved.

2. **Auditable Community Verification**:
   - Verification actions: `CONFIRM_EXISTS`, `STILL_EXPERIENCING`, `BECOME_WORSE`, `APPEARS_RESOLVED`, `INACCURATE`.
   - Safeguards: 1 active verification per user per issue, reporter self-verification blocked, sliding-window rate limiting, burst-voting suspicious-pattern detection, and immutable `verification_history`.

3. **Modular AI, Computer Vision, NLP & Predictive ML**:
   - **Image & Video Detection** (`ai_models/image_detection`, `ai_models/video_processing`): Supports Ultralytics YOLOv8 + OpenCV + FFmpeg frame sampling. When trained weights (`.pt`) or FFmpeg are absent, runs in clearly labeled **AI Demo Fallback Mode** (`is_demo_fallback: true`) and never fabricates trained model accuracy.
   - **Multilingual NLP** (`ai_models/nlp`): Supports English (`en`), Hindi (`hi`), and Gujarati (`gu`) using Scikit-learn TF-IDF + Logistic Regression for category classification, keyword extraction, severity estimation, and summary generation.
   - **Duplicate Issue Detection** (`ai_models/duplicate_detection`): Combines Sentence Transformers (with Scikit-learn TF-IDF fallback), category match, Haversine geographic distance, and temporal decay.
   - **Predictive ML** (`ai_models/prediction`, `ai_models/training`): Scikit-learn `RandomForestClassifier` (priority prediction), `GradientBoostingRegressor` (resolution window with uncertainty range & non-SLA disclaimer), `DBSCAN` geospatial hotspot clustering, recurring ward prediction, and trend forecasting.
   - **Generative AI Adapter** (`backend/app/ai/llm_service.py`): Configurable `openai`, `gemini`, `openai_compatible`, or deterministic local fallback (`LLM_PROVIDER=none`) with prompt-injection protection and rate limiting.

4. **Database & GIS**:
   - Normalized 29+ table schema managed via **Alembic** migrations (`backend/migrations/`).
   - Configured for **PostgreSQL + PostGIS** (`Geography(POINT, 4326)`) in Docker/production, with seamless SQLite support for local standalone testing.

---

## Service Ports

| Service | URL |
|---|---|
| Frontend (Vite + React) | `http://localhost:5173` |
| Backend API (FastAPI) | `http://localhost:8000` |
| Interactive OpenAPI Docs | `http://localhost:8000/docs` |
| Health Check | `http://localhost:8000/api/v1/health` |
| PostgreSQL + PostGIS | `localhost:5432` |
| Redis | `localhost:6379` |

---

## Option 1: Docker Compose Execution (Recommended Full Stack)

Starts PostgreSQL + PostGIS, Redis, FastAPI Backend, Celery Background Worker, and React Frontend:

```bash
cd civicai
cp .env.example .env
docker compose up --build
```

The backend container automatically runs:
1. `alembic upgrade head` (creates PostGIS extension and all tables)
2. `python /app/scripts/seed_data.py` (loads development demo accounts & sample Ahmedabad issues)
3. `uvicorn app.main:app --host 0.0.0.0 --port 8000`

> To build a smaller backend image without PyTorch/Ultralytics weights:
> `docker compose build --build-arg INSTALL_FULL_AI=false backend celery_worker`

---

## Option 2: Separate Local Development Execution (macOS / Linux / Windows)

### 1. Backend Setup

```bash
cd civicai/backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-core.txt
# Optional full DL/CV stack:
# pip install -r requirements.txt

# Train & serialize Scikit-learn ML models (creates ai_models/artifacts/*.joblib)
PYTHONPATH=.. python ../ai_models/training/train_models.py

# Run database migrations & seed development data (uses local SQLite if DATABASE_URL is unset)
alembic upgrade head
PYTHONPATH=.. python ../scripts/seed_data.py

# Start FastAPI server on port 8000
PYTHONPATH=..:. uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend Setup

```bash
cd civicai/frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Development Demo Accounts (Dev/Demo Only)

| Role | Email | Password |
|---|---|---|
| Citizen | `citizen@civicai.org` | `Citizen@123` |
| Citizen 2 | `citizen2@civicai.org` | `Citizen@123` |
| Community Moderator | `moderator@civicai.org` | `Moderator@123` |
| Administrator | `admin@civicai.org` | `Admin@123` |
| Department Staff | `staff@civicai.org` | `Staff@123` |

---

## Running Automated Tests

### Backend Tests (`pytest`)
```bash
cd civicai/backend
PYTHONPATH=..:. .venv/bin/pytest -v
```

### Frontend Tests (`vitest`) & Production Build
```bash
cd civicai/frontend
npm test
npm run build
```

---

## AI Model Modes & Training Notes

- **Computer Vision**: Place trained Ultralytics YOLOv8 civic weights at `./ai_models/weights/civic_yolov8n.pt` (or set `YOLO_WEIGHTS_PATH`). Dataset YAML template is generated at `ai_models/training/civic_yolo_dataset.yaml`. Without weights, the detector explicitly runs in `AI Demo Mode` (`is_demo_fallback: true`).
- **Generative AI**: Set `LLM_PROVIDER` (`openai`, `gemini`, or `openai_compatible`) and `LLM_API_KEY` in `.env`. Without an API key (`LLM_PROVIDER=none`), grounded local fallbacks are used.
- **External Notifications**: Email (SMTP), SMS (Twilio), and WhatsApp integrations record `skipped_provider_unconfigured` unless credentials are provided in `.env`—external delivery is never faked.
