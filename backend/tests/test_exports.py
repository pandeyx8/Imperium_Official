import asyncio
import io
from pathlib import Path

import openpyxl
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

TEST_DATA_DIR = Path(__file__).parent / "data"


@pytest.mark.asyncio
async def test_export_pdf_and_excel_endpoints():
    """
    Verifies that:
    1. GET /api/v1/analyses/{id}/export/pdf generates a valid, formatted PDF document.
    2. GET /api/v1/analyses/{id}/export/excel generates a multi-sheet normalized Excel workbook.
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

        # 1. Test PDF Export
        pdf_resp = await client.get(f"/api/v1/analyses/{analysis_id}/export/pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert "attachment" in pdf_resp.headers["content-disposition"]
        assert pdf_resp.content.startswith(b"%PDF-")
        assert len(pdf_resp.content) > 1000

        # 2. Test Excel Export
        excel_resp = await client.get(f"/api/v1/analyses/{analysis_id}/export/excel")
        assert excel_resp.status_code == 200
        assert (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            in excel_resp.headers["content-type"]
        )
        assert "attachment" in excel_resp.headers["content-disposition"]

        # Verify workbook structure
        wb = openpyxl.load_workbook(io.BytesIO(excel_resp.content))
        expected_sheets = [
            "Executive Overview",
            "Department Analytics",
            "Recruiter Leaderboard",
            "Clean Student Records",
            "Data Quality & Audit Log",
        ]
        for sheet_name in expected_sheets:
            assert sheet_name in wb.sheetnames
            ws = wb[sheet_name]
            assert ws.max_row >= 2  # Has header and data rows
