import uuid
from typing import Any

from pydantic import BaseModel, Field


class ValidationIssueItem(BaseModel):
    severity: str = Field(description="Issue severity: ERROR, WARNING, or INFO")
    type: str = Field(description="Machine-readable issue type")
    field: str | None = Field(default=None, description="Affected field if applicable")
    affected_records: int = Field(description="Number of affected records")
    message: str = Field(description="Human-readable explanation")
    sheet_name: str | None = Field(default=None, description="Affected sheet name")
    affected_rows: list[int] = Field(default_factory=list, description="List of affected row indices")
    sample_details: list[dict[str, Any]] = Field(default_factory=list, description="Sample issues with original/normalized values")


class FieldCoverageItem(BaseModel):
    field: str
    total_records: int
    missing_count: int
    present_count: int
    coverage_percentage: float


class ValidationSummaryResponse(BaseModel):
    analysis_id: uuid.UUID
    has_blocking_errors: bool
    total_issues: int
    error_count: int
    warning_count: int
    info_count: int
    issues: list[ValidationIssueItem]
    field_coverage: list[FieldCoverageItem]
