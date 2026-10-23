import asyncio
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

TEST_DATA_DIR = Path(__file__).parent / "data"


@pytest.mark.asyncio
async def test_narrative_api_endpoint():
    """
    Verifies that GET /api/v1/analyses/{id}/narrative generates executive
    narrative insights grounded in deterministic placement calculations.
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

        # Run process pipeline
        proc_resp = await client.post(f"/api/v1/analyses/{analysis_id}/process")
        assert proc_resp.status_code == 202

        # Poll status until completed
        for _ in range(30):
            await asyncio.sleep(0.4)
            status_resp = await client.get(f"/api/v1/analyses/{analysis_id}/status")
            if status_resp.json()["status"] in ("COMPLETED", "FAILED"):
                break

        assert status_resp.json()["status"] == "COMPLETED"

        # Request narrative insights
        narrative_resp = await client.get(f"/api/v1/analyses/{analysis_id}/narrative")
        assert narrative_resp.status_code == 200
        data = narrative_resp.json()

        assert "executive_summary" in data
        assert len(data["executive_summary"]) > 50
        assert "institutional_strengths" in data
        assert len(data["institutional_strengths"]) > 0
        assert "vulnerability_areas" in data
        assert "strategic_recommendations" in data
        assert len(data["strategic_recommendations"]) > 0
        assert data["provider_used"] in ("gemini", "openai", "deterministic_fallback")
        assert "Generated strictly from deterministic" in data["disclaimer"]
