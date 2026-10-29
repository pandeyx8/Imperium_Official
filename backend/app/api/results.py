import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

try:
    from app.core.database import get_db
    from app.models.analysis import Analysis, Dataset
    from app.schemas.results import (
        AnalysisResultsResponse,
        AnomalyItem,
        DepartmentMetric,
        OverviewKPIs,
        RecruiterMetric,
        TopStudentItem,
    )
    from app.services.analyzer import PlacementAnalyzer
except ImportError:
    from app.core.database import get_db
    from app.models.analysis import Analysis, Dataset
    from app.schemas.results import (
        AnalysisResultsResponse,
        AnomalyItem,
        DepartmentMetric,
        OverviewKPIs,
        RecruiterMetric,
        TopStudentItem,
    )
    from app.services.analyzer import PlacementAnalyzer

router = APIRouter(prefix="/analyses", tags=["Results"])


async def _get_analysis_records(analysis_id: uuid.UUID, db: AsyncSession) -> tuple[Analysis, list[dict]]:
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
            detail="No parsed records found. Please upload a spreadsheet and complete column mapping first.",
        )

    records = [r.normalized_data for r in primary_dataset.records if r.normalized_data]
    return analysis, records


@router.get("/{analysis_id}/results", response_model=AnalysisResultsResponse)
async def get_analysis_results(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> AnalysisResultsResponse:
    """
    Computes and returns full deterministic placement intelligence results:
    KPI cards, department comparisons, recruiter rankings, multi-period trends,
    missing-data metrics, and explainable anomalies.
    """
    analysis, records = await _get_analysis_records(analysis_id, db)
    return PlacementAnalyzer.analyze_dataset(
        analysis_id=analysis.id,
        title=analysis.title,
        status=analysis.status.value,
        records=records,
    )


@router.get("/{analysis_id}/results/kpis", response_model=OverviewKPIs)
async def get_analysis_kpis(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> OverviewKPIs:
    """Returns high-level placement KPI metrics (Total, Placed %, Average/Median/Max Packages)."""
    _, records = await _get_analysis_records(analysis_id, db)
    return PlacementAnalyzer.compute_overview_kpis(records)


@router.get("/{analysis_id}/results/departments", response_model=list[DepartmentMetric])
async def get_department_analysis(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> list[DepartmentMetric]:
    """Returns comparative placement statistics broken down by department / programme."""
    _, records = await _get_analysis_records(analysis_id, db)
    return PlacementAnalyzer.compute_department_metrics(records)


@router.get("/{analysis_id}/results/recruiters", response_model=list[RecruiterMetric])
async def get_recruiter_analysis(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> list[RecruiterMetric]:
    """Returns recruiter rankings, hiring counts, contribution percentages, and CTC distributions."""
    _, records = await _get_analysis_records(analysis_id, db)
    return PlacementAnalyzer.compute_recruiter_metrics(records)


@router.get("/{analysis_id}/results/top-students", response_model=list[TopStudentItem])
async def get_top_students(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> list[TopStudentItem]:
    """Returns the top ten placed students by valid package value."""
    _, records = await _get_analysis_records(analysis_id, db)
    return PlacementAnalyzer.compute_top_students(records)


@router.get("/{analysis_id}/results/anomalies", response_model=list[AnomalyItem])
async def get_analysis_anomalies(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> list[AnomalyItem]:
    """Returns explainable anomalies detected in the placement dataset."""
    _, records = await _get_analysis_records(analysis_id, db)
    return PlacementAnalyzer.compute_anomalies(records)
