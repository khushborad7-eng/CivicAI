# CivicAI Architecture & Future-Ready Design

## System Overview

```
React + TypeScript + Vite (5173)
  ├── Leaflet / OpenStreetMap GIS Views
  ├── Recharts Real-DB Impact Dashboards
  └── TanStack Query + WebSocket Client
          │
          ▼ HTTP/REST + WebSocket (/api/v1)
FastAPI Backend (8000)
  ├── Auth & RBAC (JWT + Refresh Rotation)
  ├── Issue Lifecycle & Audit Service
  ├── Community Verification (Anti-Abuse Rules)
  ├── Gamification Engine (Points, Badges, Reversal)
  ├── Modular AI Services (CV, Video, NLP, Dup, GenAI)
  └── Scikit-learn Predictive Engine
          │
          ├──► PostgreSQL + PostGIS (Primary Relational + Spatial)
          ├──► Redis + Celery (Async Video/Image Processing)
          └──► Local / S3-Compatible Media Storage
```

## Future-Ready Extension Points

- **Voice Reporting (English / Hindi / Gujarati)**: Add a Whisper/ASR adapter behind `/api/v1/ai/nlp` feeding transcribed text directly into `CivicNLPAnalyzer`.
- **WhatsApp Bot & SMS Alerts**: Plug Twilio/Meta Cloud API credentials into `.env`; `create_notification()` already tracks per-channel delivery state.
- **IoT & Smart-City Sensors**: Stream street-flooding or streetlight telemetry into `/api/v1/issues` with a dedicated service role.
- **Native Mobile Clients**: All workflows run over versioned `/api/v1/*` JSON endpoints documented at `/docs`.
