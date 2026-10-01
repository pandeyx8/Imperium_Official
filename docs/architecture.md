# Architecture Documentation - Placement Excel Analyzer

## 1. Overview

The **Placement Excel Analyzer** is a production-grade system designed for Placement Officers, Training & Placement Cells, Deans, and Directors to ingest raw student placement spreadsheets (XLSX, CSV) with non-standard column structures and generate deterministic analysis, data validation, anomalies, AI-grounded insights, and professional PDF reports.

## 2. Core Architectural Principles

1. **Separation of Deterministic Analysis and AI Insights**:
   - All numerical metrics (eligible students, placed students, placement percentage, average/median/highest packages, department comparisons, recruiter metrics) are strictly computed deterministically using standard Python libraries (`Pandas`, `NumPy`).
   - AI (LLMs) operates exclusively on structured, computed metrics for qualitative interpretation, summarization, and strategic recommendations. AI is **never** the source of truth for numerical calculations.

2. **Decoupled Monorepo Architecture**:
   - `frontend/`: Next.js App Router with TypeScript, Tailwind CSS, and shadcn/ui.
   - `backend/`: FastAPI Python application with asynchronous endpoints and Pydantic schemas.
   - `infrastructure/`: Docker and container manifests for local development and production.

3. **Analysis Pipeline**:
   ```
   Raw Spreadsheet (XLSX / CSV)
            │
            ▼
     Workbook Parser
            │
            ▼
   Structure & Header Detection
            │
            ▼
   Column Mapping & Normalizer (Canonical Field Alignment)
            │
            ▼
   Data Cleaning & Validation (Structured Warnings & Errors)
            │
            ▼
   Deterministic Calculation Engine (Metrics & Anomalies)
            │
            ▼
   AI Interpretation & Insights (Grounded in Structured Metrics)
            │
            ▼
   Interactive Dashboard & Downloadable PDF Report
   ```

## 3. Phase Roadmap

- **Phase 0 (Current)**: Architecture & Repository Setup (Monorepo, FastAPI health check, Next.js foundation, Docker foundation, environment configuration).
- **Phase 1**: PostgreSQL & Core Database Models, Alembic Migrations.
- **Phase 2**: File Upload & S3-compatible Storage Abstraction.
- **Phase 3**: Spreadsheet Parsing & Structure Detection.
- **Phase 4**: Column Mapping & Normalization Engine.
- **Phase 5**: Validation & Data Quality Engine.
- **Phase 6**: Deterministic Placement Analysis Engine.
- **Phase 7**: Redis & Celery Background Processing.
- **Phase 8**: Complete Backend REST API.
- **Phase 9**: Frontend Application (UI Screens & Visual Polish).
- **Phase 10**: AI Insights Provider Abstraction & Grounded Prompts.
- **Phase 11**: PDF Report Generation.
- **Phase 12**: Lead Capture & Usage Tracking.
- **Phase 13**: Security & Production Hardening.
- **Phase 14**: Complete Automated & E2E Testing.
- **Phase 15**: Production Readiness & Final Verification.
