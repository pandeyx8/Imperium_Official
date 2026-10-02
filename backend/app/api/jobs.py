import asyncio
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.core.database import get_db
    from app.core.logging import logger
    from app.models.analysis import Analysis, AnalysisJob, AnalysisStatus, JobStatus
    from app.schemas.job import JobStatusResponse, StartJobResponse
    from app.services.job_runner import run_analysis_pipeline
except ImportError:
    from backend.app.core.database import get_db
    from backend.app.core.logging import logger
    from backend.app.models.analysis import Analysis, AnalysisJob, AnalysisStatus, JobStatus
    from backend.app.schemas.job import JobStatusResponse, StartJobResponse
    from backend.app.services.job_runner import run_analysis_pipeline

router = APIRouter(prefix="/analyses", tags=["Processing Jobs"])


@router.post(
    "/{analysis_id}/process",
    response_model=StartJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger asynchronous analysis processing",
)
async def start_analysis_processing(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> StartJobResponse:
    """
    Kicks off the multi-stage asynchronous processing pipeline for the given analysis.
    Updates the database stage state in real-time as processing occurs.
    """
    analysis = (
        await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    ).scalar_one_or_none()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {analysis_id} was not found.",
        )

    # Create background job record
    job = AnalysisJob(
        analysis_id=analysis_id,
        status=JobStatus.PROCESSING,
        progress_percentage=5,
        current_stage="Queued",
        stage_message="Job queued for processing...",
        started_at=datetime.now(UTC),
    )
    db.add(job)
    analysis.status = AnalysisStatus.PROCESSING
    await db.commit()
    await db.refresh(job)

    # Spawn asynchronous execution task
    asyncio.create_task(run_analysis_pipeline(analysis_id, job.id))
    logger.info(f"dispatched_analysis_pipeline analysis_id={analysis_id} job_id={job.id}")

    return StartJobResponse(
        analysis_id=analysis_id,
        job_id=job.id,
        status="PROCESSING",
        message="Analysis pipeline dispatched successfully.",
    )


@router.get(
    "/{analysis_id}/status",
    response_model=JobStatusResponse,
    summary="Poll processing status and stage progression",
)
async def get_analysis_status(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> JobStatusResponse:
    """
    Returns the real-time processing status, progress percentage, current stage name,
    and stage description for the frontend progress indicator.
    """
    # Fetch most recent job for this analysis
    query = (
        select(AnalysisJob)
        .where(AnalysisJob.analysis_id == analysis_id)
        .order_by(AnalysisJob.created_at.desc())
    )
    job = (await db.execute(query)).scalars().first()

    if job:
        return JobStatusResponse(
            analysis_id=analysis_id,
            job_id=job.id,
            status=job.status.value,
            progress_percentage=job.progress_percentage,
            current_stage=job.current_stage,
            stage_message=job.stage_message,
            error_message=job.error_message,
            started_at=job.started_at,
            completed_at=job.completed_at,
        )

    # If no job is recorded yet, check if the analysis itself exists
    analysis = (
        await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    ).scalar_one_or_none()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {analysis_id} was not found.",
        )

    # Synthesize initial/fallback status from analysis record
    is_completed = analysis.status == AnalysisStatus.COMPLETED
    is_failed = analysis.status == AnalysisStatus.FAILED
    return JobStatusResponse(
        analysis_id=analysis_id,
        job_id=analysis_id,
        status=analysis.status.value,
        progress_percentage=100 if is_completed else (0 if not is_failed else 100),
        current_stage="Ready" if is_completed else ("Failed" if is_failed else "Pending"),
        stage_message=(
            "Analysis complete"
            if is_completed
            else ("Analysis failed: " + (analysis.failure_reason or "Unknown error") if is_failed else "Awaiting processing")
        ),
        error_message=analysis.failure_reason,
        started_at=analysis.created_at,
        completed_at=analysis.updated_at if is_completed else None,
    )
