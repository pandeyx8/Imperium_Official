from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

DATA_DIR = Path(__file__).parent / "data"


@pytest.mark.asyncio
async def test_upload_invalid_extension():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        invalid_file = DATA_DIR / "dataset4_invalid.txt"
        files = {"file": (invalid_file.name, invalid_file.read_bytes(), "text/plain")}
        res = await client.post("/api/v1/uploads", files=files)
    assert res.status_code == 400
    assert "Unsupported file format" in res.json()["detail"]


@pytest.mark.asyncio
async def test_upload_empty_file():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        empty_file = DATA_DIR / "dataset5_empty.xlsx"
        files = {
            "file": (
                empty_file.name,
                empty_file.read_bytes(),
                "application/octet-stream",
            )
        }
        res = await client.post("/api/v1/uploads", files=files)
    assert res.status_code == 400
    assert "empty" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_end_to_end_upload_and_mapping_pipeline():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Upload messy multi-sheet file
        messy_file = DATA_DIR / "dataset2_messy.xlsx"
        files = {
            "file": (
                messy_file.name,
                messy_file.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        }
        upload_res = await client.post("/api/v1/uploads", files=files, data={"title": "Batch 2024 Analysis"})
        assert upload_res.status_code == 201
        upload_data = upload_res.json()
        analysis_id = upload_data["analysis_id"]
        assert upload_data["status"] == "UPLOADED"

        # 2. Fetch or trigger initial mapping
        mapping_res = await client.get(f"/api/v1/analyses/{analysis_id}/mapping")
        assert mapping_res.status_code == 200
        mapping_data = mapping_res.json()
        assert mapping_data["sheet_name"] == "Final Placements"
        assert mapping_data["row_count"] == 6

        detected_cols = {c["source_name"]: c["canonical_field"] for c in mapping_data["columns"]}
        assert detected_cols.get("Candidate Name") == "student_name"
        assert detected_cols.get("Enrollment Number") == "student_identifier"
        assert detected_cols.get("Annual Package (LPA)") == "package_value"
        assert detected_cols.get("Recruiter") == "company_name"

        # 3. User updates/confirms mapping
        updated_mappings = dict(detected_cols)
        # Explicitly map Specialization -> department
        updated_mappings["Specialization"] = "department"

        save_res = await client.post(
            f"/api/v1/analyses/{analysis_id}/mapping",
            json={"mappings": updated_mappings},
        )
        assert save_res.status_code == 200
        save_data = save_res.json()
        assert save_data["status"] == "PARSED"
        assert save_data["total_records"] == 6
        assert save_data["mapped_count"] >= 5
