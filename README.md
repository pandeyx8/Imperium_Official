# Placement Excel Analyzer

> An enterprise, accreditation-grade platform for analyzing messy, real-world university placement spreadsheets, calculating verified placement KPIs deterministically, generating AI-grounded strategic narrative insights, and exporting executive PDF reports and clean multi-tab Excel workbooks.

---

## 1. Project Overview

Placement data across institutions and universities is frequently maintained in inconsistent spreadsheets with merged header banners, varied column labels, scattered currency formats, and data anomalies.

**Placement Excel Analyzer** provides a 100% verified, automated end-to-end institutional intelligence pipeline:
1. **Intelligent Ingestion**: Supports `.xlsx` and `.csv` workbooks with multi-sheet detection, header heuristic recognition, and canonical mapping.
2. **Deterministic Placement Calculations (PRD §43)**: Numerical metrics (Placement %, Average/Median/Highest CTC, Department & Recruiter distributions) are calculated using pure deterministic mathematics. AI is **never** permitted to calculate, alter, or extrapolate numbers.
3. **Data Quality & Anomaly Detection**: Automatically identifies duplicate candidates, unplaced candidates with positive CTCs, missing offer letters, and salary distribution skews.
4. **AI-Grounded Narrative Insights**: Integrates Google Gemini / OpenAI (with a 100% offline deterministic fallback) for qualitative synthesis, institutional strengths, risk watchlists, and strategic recommendations for NAAC Criteria 5.2.1 and NIRF accreditation.
5. **Multi-Format Export Engine**: Pure-Python ReportLab executive PDF reports and multi-tab clean Excel workbooks via `openpyxl`.
6. **Enterprise Security & Zero PII Leakage**: Rate-limited endpoints (`slowapi`), magic-byte upload verification, security headers middleware, and strict student PII exclusion from external prompts.

---

## 2. Architecture & Monorepo Structure

```
placement-excel-analyzer/
├── frontend/                     # Next.js 14 (App Router), TypeScript, Tailwind CSS, Recharts
│   ├── app/                      # Next.js App Router pages
│   ├── components/               # Executive UI components (Cards, Modals, Steppers, Tabs)
│   ├── lib/                      # Typed API client & utilities
│   ├── public/                   # Static branding assets
│   ├── tests/                    # Frontend smoke verification
│   ├── Dockerfile                # Multi-stage standalone Node 20-alpine container
│   └── next.config.mjs           # Next.js configuration (output: standalone)
├── backend/                      # Python FastAPI Enterprise REST API
│   ├── app/
│   │   ├── api/                  # Route handlers (/uploads, /mapping, /jobs, /narrative, /exports, /leads)
│   │   ├── core/                 # Config, DB engine, logging, rate limiter
│   │   ├── models/               # SQLAlchemy async models & Alembic migrations
│   │   ├── schemas/              # Pydantic v2 validation models
│   │   └── services/             # Parser, Normalizer, Analyzer, Exporter, Narrative
│   ├── requirements/             # Base and dev dependencies
│   ├── tests/                    # Pytest test suite (34 passing tests, 100% pass rate)
│   └── Dockerfile                # Multi-stage Python 3.12-slim production container
├── infrastructure/               # Dockerfiles & deployment orchestration
├── docs/                         # Architecture specifications & PRD compliance guides
├── docker-compose.yml            # Unified multi-service container orchestration
└── .env.example                  # Environment configuration template
```

---

## 3. Technology Stack

- **Frontend**: Next.js 14, React 18, TypeScript, Tailwind CSS, Lucide Icons, Recharts
- **Backend**: Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2.0 (asyncio), Asyncpg, Alembic, Pydantic v2
- **Data & Computations**: Pandas, NumPy, openpyxl, ReportLab
- **Security & Rate Limiting**: SlowAPI, Starlette Security Headers Middleware
- **Database**: PostgreSQL 16
- **AI Intelligence**: Google Gemini API / OpenAI API with Offline Deterministic Fallback Engine
- **Containerization**: Docker, Docker Compose, Multi-stage builds

---

## 4. Quick Start (Production Docker Orchestration)

The entire platform can be launched in production mode with a single command:

```bash
docker compose up --build
```

- **Frontend Web Application**: [http://localhost:3000](http://localhost:3000)
- **FastAPI Backend Root**: [http://localhost:8000](http://localhost:8000)
- **Interactive OpenAPI Docs**: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)
- **System Healthcheck**: [http://localhost:8000/health](http://localhost:8000/health)

---

## 5. Local Development Setup

### Backend
```bash
cd backend
python -m venv .venv

# On Windows:
.\.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

pip install -r requirements/dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## 6. Testing & Quality Verification

### Run Backend Tests (34 test cases, 100% pass rate)
```bash
cd backend
.\.venv\Scripts\python -m pytest -v
```

### Run Ruff Code Quality Check
```bash
cd backend
.\.venv\Scripts\ruff check app tests
```

### Run Frontend Production Build & Smoke Verification
```bash
cd frontend
npm run build
npm test
```

---

## 7. Master Roadmap & Completed Phases

- [x] **Phase 0**: Architecture & Monorepo Foundation
- [x] **Phase 1**: PostgreSQL Schema & Alembic Async Migrations
- [x] **Phase 2**: File Storage Abstraction & Upload Engine
- [x] **Phase 3**: Spreadsheet Parsing & Structure Detection
- [x] **Phase 4**: Column Mapping Heuristics & Canonical Normalization
- [x] **Phase 5**: Quality Audit & Anomaly Detection Engine
- [x] **Phase 6**: Deterministic Placement Analysis Engine (PRD §43)
- [x] **Phase 7**: Background 7-Stage Asynchronous Pipeline
- [x] **Phase 8**: REST API Completion & Institutional Lead Capture
- [x] **Phase 9**: Next.js 14 Interactive Web Application & Stepper
- [x] **Phase 10**: AI Executive Narrative Insights & Guardrails
- [x] **Phase 11**: Accreditation Multi-Format Exports (PDF & Excel)
- [x] **Phase 12**: Security Hardening, Rate Limiting & Zero PII Leakage Audit
- [x] **Phase 13**: Multi-Stage Containerization & Unified Docker Compose
- [x] **Phase 14**: Automated End-to-End Lifecycle & Real-World Stress Testing
- [x] **Phase 15**: Production Readiness & Handover Documentation
