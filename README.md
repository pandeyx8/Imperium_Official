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

## 7. Data Assumptions

The analyzer works best with one row per student or candidate. It maps common
column names and aliases to these canonical fields:

- **Student name** or **student identifier** (roll number, registration number,
  enrollment number, or equivalent)
- **Department / branch** (optional, but required for meaningful department
  comparisons)
- **Placement status**
- **Company / recruiter** (recommended for placed records)
- **Package / CTC** (optional; values are normalized to annual INR)
- **Placement year / period** (optional; required for trend analysis)

The uploaded workbook should contain a student-level placement table rather than
only pre-calculated totals. Header rows may include banners or merged cells, but
the actual column headers and data must be readable by the parser. Empty,
`N/A`, `NA`, `-`, and similar values are treated as missing.

## 8. Supported Formats

- **`.xlsx`** Excel workbooks, including workbooks with multiple worksheets,
  merged or multi-row headers, and summary sheets.
- **`.csv`** comma-separated files with a single tabular dataset.

The parser selects the most likely student-placement worksheet and classifies
internship, dashboard, company-summary, and department-summary worksheets to
avoid counting aggregate sheets as student records. Uploads must be non-empty
and pass the file type and signature checks. Other spreadsheet formats, such as
`.xls`, `.ods`, and `.xlsb`, are not supported.

## 9. Deterministic Scoring Rules

All numerical results are calculated from normalized records; the AI provider
does not calculate or modify metrics.

- **Placed records** are records normalized to `PLACED` from values such as
  `placed`, `selected`, `yes`, or `offer`. Explicit unplaced values such as
  `unplaced`, `not placed`, `no`, and `rejected` are normalized to `UNPLACED`.
  When no status column is available, a record with a company or package is
  inferred as placed; an unrecognized explicit status remains reviewable.
- **Placement percentage** is
  `placed students / eligible students × 100`, rounded to two decimals. If an
  eligibility column is present, only explicitly eligible records are used as
  the denominator. Without eligibility data, all uploaded candidate records are
  used and the result is marked as an estimate based on the available data.
- **Package statistics** (average, median, lowest, and highest) use positive
  package values from placed records only. Statistics are omitted when no valid
  package values are available.
- **Package normalization** converts LPA/lakh values to annual INR, annualizes
  monthly values, and preserves explicit annual INR values. Recruiter and
  department percentages use the same placed-record counts and are rounded to
  two decimals.
- **Trends** are reported only when at least two distinct placement periods are
  present. Missing periods do not create synthetic trend data.
- **Anomalies** include placed records without a recruiter, unplaced records
  with a recruiter or package, and extreme package values. Statistical package
  outliers require at least five valid packages and exceed three standard
  deviations above the mean or ₹1.5 crore.

## 10. Limitations

- Eligibility is estimated from all candidate records when no eligibility field
  is provided; institutional policy cannot be inferred.
- Heuristic column mapping may require review for unusual headers or layouts.
- Summary-only files cannot support reliable student-level or detailed
  department and recruiter analysis.
- Ambiguous units, missing values, duplicates, and contradictory data can affect
  results; warnings do not repair the source file.
- Trends require at least two placement periods, and AI narratives are qualitative rather than official accreditation evidence.

## 11. Accounts and Administration

Users can create an email/password account to associate uploaded analyses,
preferences, and advisor inquiries with their account. Signed-in users can
review their saved analyses from the account panel.

Administrators use the same login form with an account whose `role` is
`admin`. Admins can view submitted advisor inquiries, including contact
details, consent preferences, linked analysis IDs, and submission dates.
Configure `ADMIN_BOOTSTRAP_NAME`, `ADMIN_BOOTSTRAP_EMAIL`,
`ADMIN_BOOTSTRAP_PASSWORD`, and a strong `AUTH_SECRET_KEY` before the first
deployment, then run `alembic upgrade head`.
