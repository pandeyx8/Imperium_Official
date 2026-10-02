import asyncio
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

TEST_DATA_DIR = Path(__file__).parent / "data"


@pytest.mark.asyncio
async def test_lead_capture():
    """Verify institutional lead capture endpoint works with validation and persistence."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "name": "Dr. Ramesh Verma",
            "official_email": "tpo@nit-example.edu.in",
            "institution": "National Institute of Technology Example",
            "designation": "Head, Training & Placement",
            "consent_given": True,
            "communication_preference": True,
        }

        response = await client.post("/api/v1/leads", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == payload["name"]
        assert data["official_email"] == payload["official_email"]
        assert data["institution"] == payload["institution"]
        assert data["designation"] == payload["designation"]
        assert "id" in data


@pytest.mark.asyncio
async def test_full_pipeline_process_and_status():
    """
    End-to-End test of asynchronous processing:
    1. Upload workbook
    2. Start process via /analyses/{id}/process
    3. Poll /analyses/{id}/status until completion
    4. Fetch deterministic results via /analyses/{id}/results
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        file_path = TEST_DATA_DIR / "dataset1_clean.xlsx"
        files = {
            "file": (
                file_path.name,
                file_path.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        }
        upload_resp = await client.post("/api/v1/uploads", files=files)
        assert upload_resp.status_code == 201
        analysis_id = upload_resp.json()["analysis_id"]

        # Trigger processing pipeline
        proc_resp = await client.post(f"/api/v1/analyses/{analysis_id}/process")
        assert proc_resp.status_code == 202
        proc_data = proc_resp.json()
        assert proc_data["analysis_id"] == analysis_id
        assert proc_data["status"] == "PROCESSING"

        # Poll status until COMPLETED (with a timeout of 10s)
        max_retries = 30
        final_status = None
        for _ in range(max_retries):
            await asyncio.sleep(0.4)
            status_resp = await client.get(f"/api/v1/analyses/{analysis_id}/status")
            assert status_resp.status_code == 200
            status_data = status_resp.json()
            final_status = status_data["status"]
            if final_status in ("COMPLETED", "FAILED"):
                break

        assert final_status == "COMPLETED", f"Pipeline did not complete. Status payload: {status_data}"
        assert status_data["progress_percentage"] == 100
        assert status_data["current_stage"] == "Preparing dashboard"

        # Now verify results are ready
        results_resp = await client.get(f"/api/v1/analyses/{analysis_id}/results")
        assert results_resp.status_code == 200
        data = results_resp.json()
        assert "kpis" in data
        kpis = data["kpis"]
        assert kpis["total_students"] == 6
        assert kpis["placed_students"] == 5
        assert kpis["unplaced_students"] == 1
        assert round(kpis["placement_percentage"], 1) == 83.3
        assert len(data["departments"]) > 0
        assert len(data["recruiters"]) > 0
