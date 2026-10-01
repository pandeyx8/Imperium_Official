# Placement Excel Analyzer

> A production-grade system for analyzing messy, real-world university placement spreadsheets, calculating verified placement KPIs deterministically, and generating AI-grounded strategic insights and executive PDF reports.

---

## 1. Project Overview

Placement data across universities and colleges is commonly maintained in inconsistent spreadsheets with non-standard column headers, varying status formats, and scattered package notations.

**Placement Excel Analyzer** provides an automated end-to-end pipeline:
1. **Intelligent Ingestion**: Supports `.xlsx` and `.csv` workbooks with multi-sheet detection, header recognition, and non-standard column mapping.
2. **Deterministic Calculations**: Numerical metrics (Placement %, Average/Median/Max Package, Department & Recruiter distributions) are calculated using pure application logic (never guessed or fabricated by AI).
3. **Data Quality & Anomaly Detection**: Uncovers missing fields, duplicate records, mismatched CTC entries, and provides actionable data-quality warnings.
4. **AI-Grounded Insights**: Integrates LLMs strictly to generate strategic narrative insights and executive recommendations grounded directly in deterministic calculation results.
5. **Interactive Dashboard & Executive PDF**: Full visual drill-downs, charts, and downloadable PDF reports.

---

## 2. Architecture & Monorepo Structure

```
placement-excel-analyzer/
├── frontend/                     # Next.js (App Router), TypeScript, Tailwind CSS
│   ├── app/                      # Next.js App Router pages
│   ├── components/               # UI components
│   ├── lib/                      # Client utilities & API client
│   ├── public/                   # Static assets
│   └── tests/                    # Frontend tests
├── backend/                      # Python FastAPI REST API
│   ├── app/
│   │   ├── api/                  # Route handlers (/health, /analyses, etc.)
│   │   ├── core/                 # App configuration & structured logging
│   │   ├── models/               # Database ORM models
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # Pure calculation & transformation engines
│   │   └── workers/              # Celery background tasks
│   ├── requirements/             # Base and dev dependencies
│   └── tests/                    # Pytest test suite
├── infrastructure/               # Dockerfiles & container orchestration
├── docs/                         # Specifications & architecture guides
├── docker-compose.yml            # Local dev services (FastAPI, Next.js, Postgres, Redis)
└── .env.example                  # Environment configuration template
```

---

## 3. Technology Stack

- **Frontend**: Next.js (App Router), TypeScript, Tailwind CSS, Lucide Icons
- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2
- **Data & Computations**: Pandas, NumPy, openpyxl
- **Database**: PostgreSQL (Phase 1)
- **Background Jobs**: Redis & Celery (Phase 7)
- **File Storage**: S3-compatible object storage abstraction (Phase 2)
- **AI Engine**: Modular LLM provider abstraction (Gemini / Anthropic / OpenAI) (Phase 10)
- **Testing**: Pytest (Backend), Playwright (Frontend/E2E)

---

## 4. Setup & Local Development

### Prerequisites
- Node.js >= 18
- Python >= 3.11
- Docker & Docker Compose (optional for containerized setup)

### Environment Configuration
Copy `.env.example` to configure your environment:
```bash
cp .env.example .env
```

### Backend Setup (Local)
```bash
cd backend
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

pip install -r requirements/dev.txt
uvicorn app.main:app --reload --port 8000
```
- API Root: `http://localhost:8000`
- Health Endpoint: `http://localhost:8000/health`
- Interactive Swagger Docs: `http://localhost:8000/api/v1/docs`

### Frontend Setup (Local)
```bash
cd frontend
npm install
npm run dev
```
- Frontend Application: `http://localhost:3000`

---

## 5. Testing

### Run Backend Tests
```bash
cd backend
pytest tests/
```

---

## 6. Project Roadmap & Phases

- [x] **Phase 0**: Architecture & Repository Setup
- [ ] **Phase 1**: PostgreSQL & Core Database
- [ ] **Phase 2**: File Upload & Storage Abstraction
- [ ] **Phase 3**: Spreadsheet Parsing & Structure Detection
- [ ] **Phase 4**: Column Mapping & Normalization Engine
- [ ] **Phase 5**: Validation & Data Quality Engine
- [ ] **Phase 6**: Deterministic Placement Analysis Engine
- [ ] **Phase 7**: Background Processing (Celery + Redis)
- [ ] **Phase 8**: Backend API Completion
- [ ] **Phase 9**: Frontend Application
- [ ] **Phase 10**: AI Insights Integration
- [ ] **Phase 11**: PDF Report Generation
- [ ] **Phase 12**: Lead Capture & Usage Tracking
- [ ] **Phase 13**: Security & Production Hardening
- [ ] **Phase 14**: Complete Automated Testing
- [ ] **Phase 15**: Production Readiness
