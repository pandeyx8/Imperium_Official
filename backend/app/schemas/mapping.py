import uuid
from typing import Any

from pydantic import BaseModel, Field


class ColumnMappingItem(BaseModel):
    source_name: str
    normalized_name: str
    canonical_field: str | None
    confidence_score: float
    is_ambiguous: bool
    sample_values: list[Any] = Field(default_factory=list)


class MappingResponse(BaseModel):
    analysis_id: uuid.UUID
    sheet_name: str
    row_count: int
    column_count: int
    header_row_index: int
    columns: list[ColumnMappingItem]
    canonical_options: dict[str, str]


class SaveMappingRequest(BaseModel):
    # Mapping of source column name -> canonical field name (or None if unmapped)
    mappings: dict[str, str | None]


class SaveMappingResponse(BaseModel):
    analysis_id: uuid.UUID
    status: str
    mapped_count: int
    total_records: int
    message: str
