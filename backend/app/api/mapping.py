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
    )
    from app.services.parser import SpreadsheetParser
    from app.services.storage import storage_service
except ImportError:
    from backend.app.core.database import get_db
    from backend.app.core.logging import logger
    from backend.app.models.analysis import (
        Analysis,
        AnalysisStatus,
        Dataset,
        DatasetColumn,
        DatasetRecord,
    )
    from backend.app.schemas.mapping import (
        ColumnMappingItem,
        MappingResponse,
        SaveMappingRequest,
        SaveMappingResponse,
    )
    from backend.app.services.normalizer import (
        CANONICAL_FIELDS,
        ColumnNormalizer,
        DatasetProcessor,
    )
    from backend.app.services.parser import SpreadsheetParser
    from backend.app.services.storage import storage_service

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

        primary_dataset = Dataset(
            analysis_id=analysis.id,
            sheet_name=parsed_sheet.sheet_name,
            is_primary=True,
            row_count=len(parsed_sheet.records),
            column_count=len(parsed_sheet.columns),
            header_row_index=parsed_sheet.header_row_index,
        )
        db.add(primary_dataset)
        await db.flush()

        # Generate column mappings with confidence scoring
        seen_canonical: dict[str, list] = {}
        dataset_columns = []

        for col_name in parsed_sheet.columns:
            matched_field, conf_score = ColumnNormalizer.match_column(col_name)
            normalized_name = ColumnNormalizer.clean_column_name(col_name)
            sample_vals = parsed_sheet.sample_views_previews = parsed_sheet.sample_previews.get(col_name, [])

            if matched_field:
                seen_canonical.setdefault(matched_field, []).append(col_name)

            col_model = DatasetColumn(
                dataset_id=primary_dataset.id,
                source_name=col_name,
                normalized_name=normalized_name,
                canonical_field=matched_field,
                confidence_score=conf_score,
                is_ambiguous=False,
                sample_values=sample_vals,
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
        col_mappings = {c.source_name: c.canonical_field for c in dataset_columns}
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

    # Prepare response items
    column_items = [
        ColumnMappingItem(
            source_name=c.source_name,
            normalized_name=c.normalized_name,
            canonical_field=c.canonical_field,
            confidence_score=c.confidence_score,
            is_ambiguous=c.is_ambiguous,
            sample_values=c.sample_values or [],
        )
        for c in primary_dataset.columns
    ]

    canonical_options = {k: v["label"] for k, v in CANONICAL_FIELDS.items()}

    return MappingResponse(
        analysis_id=analysis.id,
        sheet_name=primary_dataset.sheet_name,
        row_count=primary_dataset.row_count,
        column_count=primary_dataset.column_count,
        header_row_index=primary_dataset.header_row_index,
        columns=column_items,
        canonical_options=canonical_options,
    )


@router.post("/{analysis_id}/mapping", response_model=SaveMappingResponse)
async def update_column_mapping(
    analysis_id: uuid.UUID,
    payload: SaveMappingRequest,
    db: AsyncSession = Depends(get_db),
) -> SaveMappingResponse:
    """
    Saves user-confirmed or updated column mappings and re-normalizes dataset records.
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

    # Update columns
    user_mappings = payload.mappings
    mapped_count = 0
    for col in primary_dataset.columns:
        if col.source_name in user_mappings:
            col.canonical_field = user_mappings[col.source_name]
            col.is_ambiguous = False
            if col.canonical_field:
                mapped_count += 1

    # Load raw records and re-process normalized data
    latest_file = analysis.files[-1]
    file_bytes = await storage_service.get_file_bytes(latest_file.file_path)
    parsed_wb = SpreadsheetParser.parse_file(latest_file.original_filename, file_bytes)

    col_mapping_dict = {c.source_name: c.canonical_field for c in primary_dataset.columns}
    reprocessed = DatasetProcessor.process_records(
        columns=parsed_wb.parsed_sheet.columns,
        column_mappings=col_mapping_dict,
        raw_records=parsed_wb.parsed_sheet.records,
    )

    # Delete old records and re-insert normalized records
    # Fetch existing records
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
    )
