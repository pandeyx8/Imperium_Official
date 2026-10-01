from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

DATA_DIR = Path(__file__).parent / "data"


@pytest.mark.asyncio
async def test_validation_and_results_api_pipeline():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Upload clean dataset
        clean_file = DATA_DIR / "dataset1_clean.xlsx"
        files = {
            "file": (
                clean_file.name,
                clean_file.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        }
        upload_res = await client.post("/api/v1/uploads", files=files, data={"title": "Clean Analysis For Results"})
        assert upload_res.status_code == 201
        analysis_id = upload_res.json()["analysis_id"]

        # 2. Trigger mapping so records are parsed & normalized in DB
        mapping_res = await client.get(f"/api/v1/analyses/{analysis_id}/mapping")
        assert mapping_res.status_code == 200

        # 3. Test Validation API
        val_res = await client.get(f"/api/v1/analyses/{analysis_id}/validation")
        assert val_res.status_code == 200
        val_data = val_res.json()
        assert val_data["analysis_id"] == analysis_id
        assert val_data["has_blocking_errors"] is False
        assert len(val_data["field_coverage"]) > 0

        # 4. Test Results Full Payload API
        results_res = await client.get(f"/api/v1/analyses/{analysis_id}/results")
        assert results_res.status_code == 200
        res_data = results_res.json()
        assert res_data["analysis_id"] == analysis_id
        assert res_data["kpis"]["total_students"] == 6
        assert res_data["kpis"]["placed_students"] == 5
        assert res_data["kpis"]["placement_percentage"] > 80.0
        assert res_data["kpis"]["highest_package"] == 1800000.0
        assert len(res_data["departments"]) > 0
        assert len(res_data["recruiters"]) > 0

        # 5. Test Discrete Sub-endpoints
        kpi_res = await client.get(f"/api/v1/analyses/{analysis_id}/results/kpis")
        assert kpi_res.status_code == 200
        assert kpi_res.json()["total_students"] == 6

        dept_res = await client.get(f"/api/v1/analyses/{analysis_id}/results/departments")
        assert dept_res.status_code == 200
        dept_names = [d["department"] for d in dept_res.json()]
        assert "CSE" in dept_names

        rec_res = await client.get(f"/api/v1/analyses/{analysis_id}/results/recruiters")
        assert rec_res.status_code == 200
        rec_names = [r["company_name"] for r in rec_res.json()]
        assert "Google" in rec_names

        anom_res = await client.get(f"/api/v1/analyses/{analysis_id}/results/anomalies")
        assert anom_res.status_code == 200
        assert isinstance(anom_res.json(), list)
