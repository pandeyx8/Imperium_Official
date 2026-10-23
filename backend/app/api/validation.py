import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

try:
    from app.core.database import get_db
    from app.models.analysis import Analysis, Dataset, IssueSeverity, ValidationIssue
    from app.schemas.validation import FieldCoverageItem, ValidationIssueItem, ValidationSummaryResponse
    from app.services.validator import DataQualityValidator
except ImportError:
    from backend.app.core.database import get_db
    from backend.app.models.analysis import Analysis, Dataset, IssueSeverity, ValidationIssue
    from backend.app.schemas.validation import FieldCoverageItem, ValidationIssueItem, ValidationSummaryResponse
    from backend.app.services.validator import DataQualityValidator

router = APIRouter(prefix="/analyses", tags=["Validation"])


@router.get("/{analysis_id}/validation", response_model=ValidationSummaryResponse)
async def get_analysis_validation(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> ValidationSummaryResponse:
    """
    Runs comprehensive data quality validation and returns field coverage
    statistics, duplicate detections, logical inconsistencies, and anomalies.
    Persists issues to PostgreSQL.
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
            detail="No parsed records found for this analysis. Please complete column mapping first.",
        )

    # Extract normalized and raw records
    normalized_records = [r.normalized_data for r in primary_dataset.records if r.normalized_data]
    raw_records = [r.raw_data for r in primary_dataset.records if r.raw_data]

    # Run validation engine
    validation_res = DataQualityValidator.validate_records(
        records=normalized_records,
        raw_records=raw_records,
        sheet_name=primary_dataset.sheet_name,
    )

    # Persist validation issues to database: delete old issues and insert current
    del_query = select(ValidationIssue).where(ValidationIssue.analysis_id == analysis.id)
    existing_issues = (await db.execute(del_query)).scalars().all()
    for ei in existing_issues:
        await db.delete(ei)
    await db.flush()

    for issue in validation_res.issues:
        sev_enum = IssueSeverity[issue["severity"]]
        issue_model = ValidationIssue(
            analysis_id=analysis.id,
            severity=sev_enum,
            issue_type=issue["type"],
            field_name=issue.get("field"),
            affected_records=issue["affected_records"],
            message=issue["message"],
            details={
                "sheet_name": issue.get("sheet_name"),
                "affected_rows": issue.get("affected_rows", []),
                "sample_details": issue.get("sample_details", []),
            },
        )
        db.add(issue_model)

    await db.commit()

    # Calculate counts
    error_cnt = sum(1 for i in validation_res.issues if i["severity"] == "ERROR")
    warning_cnt = sum(1 for i in validation_res.issues if i["severity"] == "WARNING")
    info_cnt = sum(1 for i in validation_res.issues if i["severity"] == "INFO")

    issue_items = [
        ValidationIssueItem(
            severity=i["severity"],
            type=i["type"],
            field=i.get("field"),
            affected_records=i["affected_records"],
            message=i["message"],
            sheet_name=i.get("sheet_name"),
            affected_rows=i.get("affected_rows", []),
            sample_details=i.get("sample_details", []),
        )
        for i in validation_res.issues
    ]

    coverage_items = [
        FieldCoverageItem(
            field=c["field"],
            total_records=c["total_records"],
            missing_count=c["missing_count"],
            present_count=c["present_count"],
            coverage_percentage=c["coverage_percentage"],
        )
        for c in validation_res.field_coverage
    ]

    return ValidationSummaryResponse(
        analysis_id=analysis.id,
        has_blocking_errors=validation_res.has_blocking_errors,
        total_issues=len(validation_res.issues),
        error_count=error_cnt,
        warning_count=warning_cnt,
        info_count=info_cnt,
        issues=issue_items,
        field_coverage=coverage_items,
    )
