import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

try:
    from app.core.database import get_db
    from app.core.limiter import limiter
    from app.models.analysis import Analysis, Dataset
    from app.schemas.narrative import NarrativeInsightsResponse
    from app.services.analyzer import PlacementAnalyzer
    from app.services.narrative import NarrativeEngine
except ImportError:
    from backend.app.core.database import get_db
    from backend.app.core.limiter import limiter
    from backend.app.models.analysis import Analysis, Dataset
    from backend.app.schemas.narrative import NarrativeInsightsResponse
    from backend.app.services.analyzer import PlacementAnalyzer
    from backend.app.services.narrative import NarrativeEngine

router = APIRouter(prefix="/analyses", tags=["AI Executive Narrative"])


@router.get(
    "/{analysis_id}/narrative",
    response_model=NarrativeInsightsResponse,
    summary="Generate AI qualitative narrative insights and recommendations",
)
@limiter.limit("30/minute")
async def get_analysis_narrative(
    request: Request,
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> NarrativeInsightsResponse:
    """
    Synthesizes executive qualitative intelligence, institutional strengths,
    vulnerabilities, and strategic accreditation recommendations grounded on
    deterministic placement metrics (PRD Section 18).
    """
    query = (
        select(Analysis)
        .options(selectinload(Analysis.datasets).selectinload(Dataset.records))
        .where(Analysis.id == analysis_id)
    )
    analysis = (await db.execute(query)).scalar_one_or_none()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found.",
        )

    primary_dataset = next((d for d in analysis.datasets if d.is_primary), None)
    if not primary_dataset or not primary_dataset.records:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No processed records found for this analysis.",
        )

    records = [r.normalized_data for r in primary_dataset.records if r.normalized_data]
    results = PlacementAnalyzer.analyze_dataset(
        analysis_id=analysis.id,
        title=analysis.title,
        status=analysis.status.value,
        records=records,
    )

    return await NarrativeEngine.generate_narrative(analysis.id, results)
