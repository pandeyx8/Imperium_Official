import asyncio
import io
from pathlib import Path

import openpyxl
import pytest
from httpx import ASGITransport, AsyncClient

try:
    from app.main import app
except ImportError:
    from backend.app.main import app

TEST_DATA_DIR = Path(__file__).parent / "data"


@pytest.mark.asyncio
async def test_complete_institutional_user_lifecycle():
    """
    Comprehensive End-to-End Integration Test executing the complete 10-step institutional lifecycle:
    1. System Health
    2. File Ingestion
    3. Column Mapping Inspection & Confirmation
    4. Async Processing Pipeline Initiation
    5. Real-Time Status Progression to COMPLETED
    6. Ground-Truth Deterministic Results & KPIs
    7. Qualitative AI Narrative Insights with Guardrail
    8. Executive PDF Report Download & Binary Validation
    9. Clean 5-Tab Excel Workbook Download & Sheet Validation
    10. Institutional Dean/TPO Lead Capture
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Step 1: System Health Verification
        health_resp = await client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["status"] == "ok"

        # Step 2: Upload Raw Spreadsheet
        file_path = TEST_DATA_DIR / "dataset1_clean.xlsx"
        files = {
            "file": (
                "annual_placement_2024.xlsx",
                file_path.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        }
        upload_resp = await client.post(
            "/api/v1/uploads",
            files=files,
            data={"title": "NIT Campus Placements 2024"},
        )
        assert upload_resp.status_code == 201
        upload_data = upload_resp.json()
        analysis_id = upload_data["analysis_id"]
        assert upload_data["status"] == "UPLOADED"

        # Step 3: Column Mapping Inspection & Confirmation
        mapping_get_resp = await client.get(f"/api/v1/analyses/{analysis_id}/mapping")
        assert mapping_get_resp.status_code == 200
        mapping_data = mapping_get_resp.json()
        assert len(mapping_data["columns"]) > 0

        # Confirm mapping
        put_payload = {
            "mappings": {
                m["source_name"]: m["canonical_field"]
                for m in mapping_data["columns"]
                if m["canonical_field"]
            },
        }
        mapping_post_resp = await client.post(f"/api/v1/analyses/{analysis_id}/mapping", json=put_payload)
        assert mapping_post_resp.status_code == 200

        # Step 4: Asynchronous Processing Pipeline Initiation
        proc_resp = await client.post(f"/api/v1/analyses/{analysis_id}/process")
        assert proc_resp.status_code == 202
        assert proc_resp.json()["status"] == "PROCESSING"

        # Step 5: Real-time Status Progression to COMPLETED
        final_status = None
        for _ in range(40):
            await asyncio.sleep(0.3)
            status_resp = await client.get(f"/api/v1/analyses/{analysis_id}/status")
            assert status_resp.status_code == 200
            s_data = status_resp.json()
            final_status = s_data["status"]
            if final_status in ("COMPLETED", "FAILED"):
                break

        assert final_status == "COMPLETED", f"Processing failed: {s_data}"
        assert s_data["progress_percentage"] == 100

        # Step 6: Ground-Truth Deterministic Results & KPIs
        results_resp = await client.get(f"/api/v1/analyses/{analysis_id}/results")
        assert results_resp.status_code == 200
        results_data = results_resp.json()
        kpis = results_data["kpis"]
        assert kpis["total_students"] == 6
        assert kpis["placed_students"] == 5
        assert kpis["unplaced_students"] == 1
        assert round(kpis["placement_percentage"], 1) == 83.3
        assert len(results_data["departments"]) > 0
        assert len(results_data["recruiters"]) > 0

        # Step 7: Qualitative AI Narrative Insights with Guardrail
        narrative_resp = await client.get(f"/api/v1/analyses/{analysis_id}/narrative")
        assert narrative_resp.status_code == 200
        narrative_data = narrative_resp.json()
        assert narrative_data["executive_summary"]
        assert len(narrative_data["institutional_strengths"]) > 0
        assert len(narrative_data["vulnerability_areas"]) > 0
        assert len(narrative_data["strategic_recommendations"]) > 0
        assert narrative_data["provider_used"] in ("gemini", "openai", "deterministic_fallback")

        # Step 8: Executive PDF Report Download & Binary Validation
        pdf_resp = await client.get(f"/api/v1/analyses/{analysis_id}/export/pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert pdf_resp.content.startswith(b"%PDF-1.4")
        assert len(pdf_resp.content) > 1000

        # Step 9: Clean 5-Tab Excel Workbook Download & Sheet Validation
        excel_resp = await client.get(f"/api/v1/analyses/{analysis_id}/export/excel")
        assert excel_resp.status_code == 200
        assert "spreadsheetml.sheet" in excel_resp.headers["content-type"]
        excel_file = io.BytesIO(excel_resp.content)
        wb = openpyxl.load_workbook(excel_file)
        expected_sheets = [
            "Executive Overview",
            "Department Analytics",
            "Recruiter Leaderboard",
            "Clean Student Records",
            "Data Quality & Audit Log",
        ]
        assert wb.sheetnames == expected_sheets

        # Step 10: Institutional Dean/TPO Lead Capture
        lead_payload = {
            "name": "Prof. Alok Sharma",
            "official_email": "dean.placements@univ.ac.in",
            "institution": "State University of Technology",
            "designation": "Dean of Corporate Relations",
            "consent_given": True,
            "communication_preference": True,
        }
        lead_resp = await client.post("/api/v1/leads", json=lead_payload)
        assert lead_resp.status_code == 201
        assert lead_resp.json()["name"] == lead_payload["name"]
        assert "id" in lead_resp.json()
