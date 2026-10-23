import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

try:
    from app.core.database import get_db
    from app.core.limiter import limiter
    from app.models.analysis import Analysis, Dataset
    from app.services.analyzer import PlacementAnalyzer
    from app.services.exporter import ExcelExportGenerator, PDFReportGenerator
    from app.services.narrative import NarrativeEngine
except ImportError:
    from backend.app.core.database import get_db
    from backend.app.core.limiter import limiter
    from backend.app.models.analysis import Analysis, Dataset
    from backend.app.services.analyzer import PlacementAnalyzer
    from backend.app.services.exporter import ExcelExportGenerator, PDFReportGenerator
    from backend.app.services.narrative import NarrativeEngine

router = APIRouter(prefix="/analyses", tags=["Exports & Reporting"])


async def _get_analysis_data(analysis_id: uuid.UUID, db: AsyncSession):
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
    return analysis, results, records


@router.get(
    "/{analysis_id}/export/pdf",
    summary="Download executive placement intelligence report as print-ready PDF",
)
@limiter.limit("30/minute")
async def export_pdf_report(
    request: Request,
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    analysis, results, _ = await _get_analysis_data(analysis_id, db)
    narrative = await NarrativeEngine.generate_narrative(analysis.id, results)
    pdf_buffer = PDFReportGenerator.generate_report(analysis.id, results, narrative)

    filename = f"placement_intelligence_report_{str(analysis.id)[:8]}.pdf"
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/{analysis_id}/export/excel",
    summary="Download normalized clean multi-tab placement workbook as Excel",
)
@limiter.limit("30/minute")
async def export_excel_workbook(
    request: Request,
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    analysis, results, records = await _get_analysis_data(analysis_id, db)
    excel_buffer = ExcelExportGenerator.generate_workbook(analysis.id, results, records)

    filename = f"placement_data_{str(analysis.id)[:8]}.xlsx"
    return StreamingResponse(
        excel_buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
