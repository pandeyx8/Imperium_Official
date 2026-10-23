import asyncio
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import selectinload

try:
    from app.core.database import async_session_maker
    from app.core.logging import logger
    from app.models.analysis import (
        Analysis,
        AnalysisJob,
        AnalysisStatus,
        Dataset,
        DatasetColumn,
        DatasetRecord,
        IssueSeverity,
        JobStatus,
        ValidationIssue,
    )
    from app.services.analyzer import PlacementAnalyzer
    from app.services.normalizer import ColumnNormalizer, DatasetProcessor
    from app.services.parser import SpreadsheetParser
    from app.services.storage import storage_service
    from app.services.validator import DataQualityValidator
except ImportError:
    from backend.app.core.database import async_session_maker
    from backend.app.core.logging import logger
    from backend.app.models.analysis import (
        Analysis,
        AnalysisJob,
        AnalysisStatus,
        Dataset,
        DatasetColumn,
        DatasetRecord,
        IssueSeverity,
        JobStatus,
        ValidationIssue,
    )
    from backend.app.services.analyzer import PlacementAnalyzer
    from backend.app.services.normalizer import ColumnNormalizer, DatasetProcessor
    from backend.app.services.parser import SpreadsheetParser
    from backend.app.services.storage import storage_service
    from backend.app.services.validator import DataQualityValidator


async def _update_job_stage(
    analysis_id: uuid.UUID,
    job_id: uuid.UUID,
    progress: int,
    stage: str,
    message: str,
    status: JobStatus = JobStatus.PROCESSING,
    error: str | None = None,
):
    """Persists real-time stage updates to the PostgreSQL database."""
    async with async_session_maker() as db:
        job = (
            await db.execute(
                select(AnalysisJob).where(AnalysisJob.id == job_id)
            )
        ).scalar_one_or_none()
        if job:
            job.status = status
            job.progress_percentage = progress
            job.current_stage = stage
            job.stage_message = message
            job.error_message = error
            if status == JobStatus.COMPLETED or status == JobStatus.FAILED:
                job.completed_at = datetime.now(UTC)
            await db.commit()


async def run_analysis_pipeline(analysis_id: uuid.UUID, job_id: uuid.UUID) -> None:
    """
    Executes the full asynchronous analysis pipeline with real progress tracking.
    """
    logger.info(f"pipeline_started analysis_id={analysis_id} job_id={job_id}")

    try:
        # Step 1: Initialize
        await _update_job_stage(
            analysis_id, job_id, 10, "Reading workbook", "Reading uploaded spreadsheet file..."
        )
        await asyncio.sleep(0.3)

        async with async_session_maker() as db:
            query = (
                select(Analysis)
                .options(selectinload(Analysis.files), selectinload(Analysis.datasets))
                .where(Analysis.id == analysis_id)
            )
            analysis = (await db.execute(query)).scalar_one_or_none()
            if not analysis or not analysis.files:
                raise ValueError(f"Analysis {analysis_id} has no valid files uploaded.")

            latest_file = analysis.files[-1]
            file_bytes = await storage_service.get_file_bytes(latest_file.file_path)

        # Step 2: Detect structure
        await _update_job_stage(
            analysis_id, job_id, 25, "Detecting structure", "Analyzing sheets and identifying table header rows..."
        )
        await asyncio.sleep(0.3)
        parsed_wb = SpreadsheetParser.parse_file(latest_file.original_filename, file_bytes)
        parsed_sheet = parsed_wb.parsed_sheet

        # Step 3: Map columns
        await _update_job_stage(
            analysis_id, job_id, 45, "Mapping columns", "Aligning columns to canonical placement schema..."
        )
        await asyncio.sleep(0.3)

        async with async_session_maker() as db:
            # Check or create primary dataset
            dataset_query = select(Dataset).where(
                Dataset.analysis_id == analysis_id, Dataset.is_primary == True
            )
            dataset = (await db.execute(dataset_query)).scalar_one_or_none()
            if not dataset:
                sheet_class = parsed_sheet.classification if hasattr(parsed_sheet, "classification") else "STUDENT_PLACEMENTS"
                dataset = Dataset(
                    analysis_id=analysis_id,
                    sheet_name=parsed_sheet.sheet_name,
                    is_primary=True,
                    sheet_classification=sheet_class,
                    row_count=len(parsed_sheet.records),
                    column_count=len(parsed_sheet.columns),
                    header_row_index=parsed_sheet.header_row_index,
                )
                db.add(dataset)
                await db.flush()

            # Map columns if not already mapped
            cols_query = select(DatasetColumn).where(DatasetColumn.dataset_id == dataset.id)
            existing_cols = (await db.execute(cols_query)).scalars().all()

            if not existing_cols:
                seen_canonical: dict[str, list] = {}
                cols_to_add = []

                # Check if a college mapping profile matches the headers
                college_profile_mappings = None
                try:
                    from app.services.mapping_profile import MappingProfileService
                    matched_profile = await MappingProfileService.find_profile_by_headers(db, parsed_sheet.columns)
                    if matched_profile:
                        college_profile_mappings = matched_profile.column_mappings
                except Exception:
                    pass

                for idx, col_name in enumerate(parsed_sheet.columns):
                    orig_h = parsed_sheet.original_headers[idx] if idx < len(parsed_sheet.original_headers) else col_name
                    prof = parsed_sheet.profiles.get(col_name) if hasattr(parsed_sheet, "profiles") else None
                    matched_field, conf_score, evidence = ColumnNormalizer.match_column_with_evidence(
                        col_name, profile=prof, college_profile=college_profile_mappings
                    )
                    normalized_name = ColumnNormalizer.clean_column_name(col_name)
                    sample_vals = parsed_sheet.sample_previews.get(col_name, [])

                    if matched_field:
                        seen_canonical.setdefault(matched_field, []).append(col_name)

                    col_model = DatasetColumn(
                        dataset_id=dataset.id,
                        source_name=orig_h,
                        reconstructed_name=col_name,
                        normalized_name=normalized_name,
                        canonical_field=matched_field,
                        confidence_score=conf_score,
                        is_ambiguous=False,
                        sample_values=sample_vals,
                        profiling_info=prof.to_dict() if prof else None,
                        match_evidence=evidence,
                    )
                    cols_to_add.append(col_model)
                    db.add(col_model)

                for field, cols in seen_canonical.items():
                    if len(cols) > 1:
                        for col_m in cols_to_add:
                            if col_m.canonical_field == field:
                                col_m.is_ambiguous = True

                await db.flush()
                col_mappings = {c.reconstructed_name or c.source_name: c.canonical_field for c in cols_to_add}
            else:
                col_mappings = {c.reconstructed_name or c.source_name: c.canonical_field for c in existing_cols}

            await db.commit()

        # Step 4: Normalize records
        await _update_job_stage(
            analysis_id, job_id, 65, "Normalizing data", "Transforming salaries to numeric INR and standardizing statuses..."
        )
        await asyncio.sleep(0.3)
        processed_records = DatasetProcessor.process_records(
            columns=parsed_sheet.columns,
            column_mappings=col_mappings,
            raw_records=parsed_sheet.records,
        )

        async with async_session_maker() as db:
            # Delete old records if any
            records_del = select(DatasetRecord).where(DatasetRecord.dataset_id == dataset.id)
            for r in (await db.execute(records_del)).scalars().all():
                await db.delete(r)
            await db.flush()

            for r in processed_records:
                record_model = DatasetRecord(
                    dataset_id=dataset.id,
                    row_index=r["row_index"],
                    raw_data=r["raw_data"],
                    normalized_data=r["normalized_data"],
                    is_valid=r["is_valid"],
                )
                db.add(record_model)
            await db.commit()

        # Step 5: Validate records
        await _update_job_stage(
            analysis_id, job_id, 80, "Validating records", "Auditing data quality, missing fields, and duplicate candidates..."
        )
        await asyncio.sleep(0.3)
        norm_list = [r["normalized_data"] for r in processed_records]
        raw_list = [r["raw_data"] for r in processed_records]
        validation_res = DataQualityValidator.validate_records(
            records=norm_list,
            raw_records=raw_list,
            sheet_name=parsed_sheet.sheet_name,
        )

        async with async_session_maker() as db:
            # Clear old issues and persist current
            issues_del = select(ValidationIssue).where(ValidationIssue.analysis_id == analysis_id)
            for issue in (await db.execute(issues_del)).scalars().all():
                await db.delete(issue)
            await db.flush()

            for issue in validation_res.issues:
                db.add(
                    ValidationIssue(
                        analysis_id=analysis_id,
                        severity=IssueSeverity[issue["severity"]],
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
                )
            await db.commit()

        # Step 6: Calculate metrics
        await _update_job_stage(
            analysis_id, job_id, 92, "Calculating metrics", "Computing deterministic placement rates, packages, and recruiter tables..."
        )
        await asyncio.sleep(0.2)
        # Verify calculation completes without errors
        PlacementAnalyzer.compute_overview_kpis(norm_list)

        # Step 7: Completed
        async with async_session_maker() as db:
            analysis = (await db.execute(select(Analysis).where(Analysis.id == analysis_id))).scalar_one()
            analysis.status = AnalysisStatus.COMPLETED
            await db.commit()

        await _update_job_stage(
            analysis_id,
            job_id,
            100,
            "Preparing dashboard",
            "Placement analysis completed successfully. Ready for inspection.",
            status=JobStatus.COMPLETED,
        )
        logger.info(f"pipeline_completed analysis_id={analysis_id} job_id={job_id}")

    except Exception as exc:
        logger.error(f"pipeline_failed analysis_id={analysis_id} error={exc}")
        async with async_session_maker() as db:
            analysis = (await db.execute(select(Analysis).where(Analysis.id == analysis_id))).scalar_one_or_none()
            if analysis:
                analysis.status = AnalysisStatus.FAILED
                analysis.failure_reason = str(exc)
                await db.commit()

        await _update_job_stage(
            analysis_id,
            job_id,
            100,
            "Failed",
            f"Processing failed: {exc!s}",
            status=JobStatus.FAILED,
            error=str(exc),
        )
