import uuid
from typing import Any

from pydantic import BaseModel, Field


class ColumnMappingItem(BaseModel):
    source_name: str
    reconstructed_name: str | None = None
    normalized_name: str
    canonical_field: str | None
    confidence_score: float
    is_ambiguous: bool
    sample_values: list[Any] = Field(default_factory=list)
    inferred_type: str | None = None
    profiling_info: dict[str, Any] | None = None
    match_evidence: dict[str, Any] | None = None
    competing_candidates: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class MappingResponse(BaseModel):
    analysis_id: uuid.UUID
    sheet_name: str
    sheet_classification: str | None = None
    row_count: int
    column_count: int
    header_row_index: int
    columns: list[ColumnMappingItem]
    canonical_options: dict[str, str]
    canonical_fields: list[str] = Field(default_factory=list)
    institution_profile_applied: str | None = None


class SaveMappingRequest(BaseModel):
    # Mapping of source column name -> canonical field name (or None if unmapped)
    mappings: dict[str, str | None]
    sheet_name: str | None = None
    institution_name: str | None = None
    save_as_profile: bool = False
    profile_name: str | None = None


class SaveMappingResponse(BaseModel):
    analysis_id: uuid.UUID
    status: str
    mapped_count: int
    total_records: int
    message: str
    profile_saved: bool = False
