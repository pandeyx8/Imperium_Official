import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

try:
    from app.core.database import get_db
    from app.core.logging import logger
    from app.models.analysis import (
        Analysis,
        AnalysisStatus,
        Dataset,
        DatasetColumn,
        DatasetRecord,
    )
    from app.schemas.mapping import (
        ColumnMappingItem,
        MappingResponse,
        SaveMappingRequest,
        SaveMappingResponse,
    )
    from app.services.normalizer import (
        CANONICAL_FIELDS,
        ColumnNormalizer,
        DatasetProcessor,
        resolve_canonical_field,
    )
    from app.services.parser import SpreadsheetParser
    from app.services.storage import storage_service
except ImportError:
    from app.core.database import get_db
    from app.core.logging import logger
    from app.models.analysis import (
        Analysis,
        AnalysisStatus,
        Dataset,
        DatasetColumn,
        DatasetRecord,
    )
    from app.schemas.mapping import (
        ColumnMappingItem,
        MappingResponse,
        SaveMappingRequest,
        SaveMappingResponse,
    )
    from app.services.normalizer import (
        CANONICAL_FIELDS,
        ColumnNormalizer,
        DatasetProcessor,
        resolve_canonical_field,
    )
    from app.services.parser import SpreadsheetParser
    from app.services.storage import storage_service

router = APIRouter(prefix="/analyses", tags=["Mapping"])


@router.get("/{analysis_id}/mapping", response_model=MappingResponse)
async def get_or_create_mapping(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> MappingResponse:
    """
    Retrieves or generates automated column mappings with confidence scores
    for the primary placement sheet of an analysis.
    """
    # Fetch Analysis with files and datasets
    query = (
        select(Analysis)
        .options(
            selectinload(Analysis.files),
            selectinload(Analysis.datasets).selectinload(Dataset.columns),
        )
        .where(Analysis.id == analysis_id)
    )
    res = await db.execute(query)
    analysis = res.scalar_one_or_none()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {analysis_id} not found.",
        )

    if not analysis.files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analysis has no associated files.",
        )

    # Check if primary dataset already exists
    primary_dataset: Dataset | None = None
    if analysis.datasets:
        for d in analysis.datasets:
            if d.is_primary:
                primary_dataset = d
                break

    # If dataset has not been parsed yet, parse it now
    if not primary_dataset:
        latest_file = analysis.files[-1]
        file_bytes = await storage_service.get_file_bytes(latest_file.file_path)
        parsed_wb = SpreadsheetParser.parse_file(latest_file.original_filename, file_bytes)
        parsed_sheet = parsed_wb.parsed_sheet

        sheet_class = parsed_sheet.classification if hasattr(parsed_sheet, "classification") else "STUDENT_PLACEMENTS"
        primary_dataset = Dataset(
            analysis_id=analysis.id,
            sheet_name=parsed_sheet.sheet_name,
            is_primary=True,
            sheet_classification=sheet_class,
            row_count=len(parsed_sheet.records),
            column_count=len(parsed_sheet.columns),
            header_row_index=parsed_sheet.header_row_index,
        )
        db.add(primary_dataset)
        await db.flush()

        # Check if an institutional mapping profile matches the headers
        college_profile_mappings = None
        applied_profile_name = None
        try:
            from app.services.mapping_profile import MappingProfileService
            matched_profile = await MappingProfileService.find_profile_by_headers(db, parsed_sheet.columns)
            if matched_profile:
                college_profile_mappings = matched_profile.column_mappings
                applied_profile_name = f"{matched_profile.institution_name} ({matched_profile.profile_name})"
        except Exception as exc:
            logger.warning(f"mapping_profile_lookup_failed analysis_id={analysis_id} error={exc}")

        # Generate column mappings with multi-signal evidence and confidence scoring
        seen_canonical: dict[str, list] = {}
        dataset_columns = []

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
                dataset_id=primary_dataset.id,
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
            dataset_columns.append(col_model)
            db.add(col_model)

        # Flag ambiguous columns (multiple source columns mapping to the same canonical field)
        for field, cols in seen_canonical.items():
            if len(cols) > 1:
                for col_m in dataset_columns:
                    if col_m.canonical_field == field:
                        col_m.is_ambiguous = True

        # Process initial records
        col_mappings = {c.reconstructed_name or c.source_name: c.canonical_field for c in dataset_columns}
        processed_records = DatasetProcessor.process_records(
            columns=parsed_sheet.columns,
            column_mappings=col_mappings,
            raw_records=parsed_sheet.records,
        )

        for r in processed_records:
            record_model = DatasetRecord(
                dataset_id=primary_dataset.id,
                row_index=r["row_index"],
                raw_data=r["raw_data"],
                normalized_data=r["normalized_data"],
                is_valid=r["is_valid"],
            )
            db.add(record_model)

        analysis.status = AnalysisStatus.PARSED
        await db.commit()
        await db.refresh(primary_dataset, ["columns"])
    else:
        applied_profile_name = None

    # Prepare response items with rich evidence and profiling info
    column_items = []
    for c in primary_dataset.columns:
        prof_info = c.profiling_info or {}
        evidence = c.match_evidence or {}
        column_items.append(
            ColumnMappingItem(
                source_name=c.source_name,
                reconstructed_name=c.reconstructed_name,
                normalized_name=c.normalized_name,
                canonical_field=c.canonical_field,
                confidence_score=c.confidence_score,
                is_ambiguous=c.is_ambiguous,
                sample_values=c.sample_values or [],
                inferred_type=prof_info.get("inferred_type"),
                profiling_info=prof_info,
                match_evidence=evidence,
                competing_candidates=evidence.get("competing_candidates", []),
                warnings=evidence.get("warnings", []),
            )
        )

    canonical_options = {k: v["label"] for k, v in CANONICAL_FIELDS.items()}

    return MappingResponse(
        analysis_id=analysis.id,
        sheet_name=primary_dataset.sheet_name,
        sheet_classification=primary_dataset.sheet_classification,
        row_count=primary_dataset.row_count,
        column_count=primary_dataset.column_count,
        header_row_index=primary_dataset.header_row_index,
        columns=column_items,
        canonical_options=canonical_options,
        canonical_fields=list(CANONICAL_FIELDS.keys()),
        institution_profile_applied=applied_profile_name,
    )


@router.post("/{analysis_id}/mapping", response_model=SaveMappingResponse)
async def update_column_mapping(
    analysis_id: uuid.UUID,
    payload: SaveMappingRequest,
    db: AsyncSession = Depends(get_db),
) -> SaveMappingResponse:
    """
    Saves user-confirmed or updated column mappings, optionally persists as a reusable
    institutional mapping profile, and re-normalizes dataset records.
    """
    query = (
        select(Analysis)
        .options(
            selectinload(Analysis.files),
            selectinload(Analysis.datasets).selectinload(Dataset.columns),
        )
        .where(Analysis.id == analysis_id)
    )
    res = await db.execute(query)
    analysis = res.scalar_one_or_none()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    primary_dataset = next((d for d in analysis.datasets if d.is_primary), None)
    if not primary_dataset:
        raise HTTPException(status_code=400, detail="No dataset parsed for this analysis yet.")
    if payload.sheet_name and payload.sheet_name != primary_dataset.sheet_name:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Only the primary worksheet '{primary_dataset.sheet_name}' is currently "
                "supported for mapping and analysis."
            ),
        )

    # Update columns
    user_mappings = payload.mappings
    resolved_mappings: dict[str, str | None] = {}
    for col in primary_dataset.columns:
        target = user_mappings.get(col.source_name)
        if target is None and col.reconstructed_name:
            target = user_mappings.get(col.reconstructed_name)

        if target is not None or (col.source_name in user_mappings) or (col.reconstructed_name in user_mappings):
            resolved_mappings[col.source_name] = resolve_canonical_field(target)

    mapped_fields: dict[str, list[str]] = {}
    for source_name, target in resolved_mappings.items():
        if target:
            mapped_fields.setdefault(target, []).append(source_name)

    duplicate_fields = {
        field: columns for field, columns in mapped_fields.items() if len(columns) > 1
    }
    if duplicate_fields:
        duplicate_summary = "; ".join(
            f"{field}: {', '.join(columns)}" for field, columns in duplicate_fields.items()
        )
        raise HTTPException(
            status_code=400,
            detail=(
                "Each canonical field can be mapped from only one source column. "
                f"Choose one column or set the others to Ignore. Conflicts: {duplicate_summary}"
            ),
        )

    mapped_targets = set(mapped_fields)
    if not {"student_name", "student_identifier"}.intersection(mapped_targets):
        raise HTTPException(
            status_code=400,
            detail="Map at least one student identity field: Student Name or Student Identifier.",
        )
    if "placement_status" not in mapped_targets and not {
        "package_value",
        "company_name",
    }.intersection(mapped_targets):
        raise HTTPException(
            status_code=400,
            detail=(
                "Map Placement Status, or map Package / CTC or Company / Recruiter "
                "so placement status can be inferred from the records."
            ),
        )

    mapped_count = 0
    for col in primary_dataset.columns:
        target = resolved_mappings.get(col.source_name)
        col.canonical_field = target
        col.is_ambiguous = False
        if target:
            mapped_count += 1

    for columns in mapped_fields.values():
        for col in primary_dataset.columns:
            col.is_ambiguous = bool(
                col.source_name in columns and len(columns) > 1
            )

    # Save to reusable institutional mapping profile if requested or institution provided
    profile_saved = False
    if payload.save_as_profile or payload.institution_name:
        try:
            from app.services.mapping_profile import MappingProfileService
            inst_name = payload.institution_name or "Default Institution"
            prof_name = payload.profile_name or "Approved Profile"
            valid_mappings = {k: v for k, v in resolved_mappings.items() if v}
            await MappingProfileService.save_profile(
                db=db,
                institution_name=inst_name,
                column_mappings=valid_mappings,
                profile_name=prof_name,
            )
            profile_saved = True
        except Exception as e:
            logger.warning(f"failed_to_save_mapping_profile analysis_id={analysis_id} error={e}")

    # Load raw records and re-process normalized data
    latest_file = analysis.files[-1]
    file_bytes = await storage_service.get_file_bytes(latest_file.file_path)
    parsed_wb = SpreadsheetParser.parse_file(latest_file.original_filename, file_bytes)

    col_mapping_dict = {
        (c.reconstructed_name or c.source_name): c.canonical_field
        for c in primary_dataset.columns
    }
    for c in primary_dataset.columns:
        if c.source_name not in col_mapping_dict:
            col_mapping_dict[c.source_name] = c.canonical_field

    reprocessed = DatasetProcessor.process_records(
        columns=parsed_wb.parsed_sheet.columns,
        column_mappings=col_mapping_dict,
        raw_records=parsed_wb.parsed_sheet.records,
    )

    # Delete old records and re-insert normalized records
    records_query = select(DatasetRecord).where(DatasetRecord.dataset_id == primary_dataset.id)
    existing_records = (await db.execute(records_query)).scalars().all()
    for rec in existing_records:
        await db.delete(rec)
    await db.flush()

    for r in reprocessed:
        record_model = DatasetRecord(
            dataset_id=primary_dataset.id,
            row_index=r["row_index"],
            raw_data=r["raw_data"],
            normalized_data=r["normalized_data"],
            is_valid=r["is_valid"],
        )
        db.add(record_model)

    analysis.status = AnalysisStatus.PARSED
    await db.commit()

    logger.info(
        f"mappings_updated analysis_id={analysis_id} mapped_columns={mapped_count} total_records={len(reprocessed)}"
    )

    return SaveMappingResponse(
        analysis_id=analysis.id,
        status=analysis.status.value,
        mapped_count=mapped_count,
        total_records=len(reprocessed),
        message="Column mappings updated and records re-normalized successfully.",
        profile_saved=profile_saved,
    )
