import pytest
from httpx import ASGITransport, AsyncClient

try:
    from app.main import app
    from app.services.analyzer import PlacementAnalyzer
    from app.services.narrative import NarrativeEngine
except ImportError:
    from backend.app.main import app
    from backend.app.services.analyzer import PlacementAnalyzer
    from backend.app.services.narrative import NarrativeEngine


@pytest.mark.asyncio
async def test_security_headers_present():
    """Verify security headers are attached to responses."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "geolocation=()" in response.headers.get("permissions-policy", "")


@pytest.mark.asyncio
async def test_upload_magic_byte_validation():
    """Verify upload rejects fake/corrupt xlsx files missing PK signature."""
    fake_content = b"This is not a real zip or xlsx file."
    files = {"file": ("malicious.xlsx", fake_content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/uploads", files=files)
    assert response.status_code == 400
    assert "missing valid Excel archive signature" in response.json()["detail"]


@pytest.mark.asyncio
async def test_zero_pii_in_narrative_context():
    """Verify student PII (names, roll numbers) are excluded from AI prompts and results."""
    # Synthetic candidate records with PII
    raw_records = [
        {
            "student_name": "Sensitive Student A",
            "roll_number": "ROLL_CONFIDENTIAL_1001",
            "department": "Computer Science",
            "company_name": "Tech Corp",
            "package_value": 1200000.0,
            "placement_status": "PLACED",
        },
        {
            "student_name": "Private Student B",
            "roll_number": "ROLL_SECRET_9999",
            "department": "Electronics",
            "company_name": "Chamber Ltd",
            "package_value": 800000.0,
            "placement_status": "PLACED",
        },
    ]

    import uuid
    analysis_id = uuid.uuid4()
    results = PlacementAnalyzer.analyze_dataset(
        analysis_id=analysis_id,
        title="PII Audit Dataset",
        status="COMPLETED",
        records=raw_records,
    )

    prompt = NarrativeEngine._build_grounded_prompt(results)

    # Assert PII is NEVER present in AI narrative prompt
    assert "Sensitive Student A" not in prompt
    assert "ROLL_CONFIDENTIAL_1001" not in prompt
    assert "Private Student B" not in prompt
    assert "ROLL_SECRET_9999" not in prompt

    # But aggregate factual metrics are present
    assert "Computer Science" in prompt
    assert "Tech Corp" in prompt
