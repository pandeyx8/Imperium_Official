import uuid

from pydantic import BaseModel, Field


class ValidationIssueItem(BaseModel):
    severity: str = Field(description="Issue severity: ERROR, WARNING, or INFO")
    type: str = Field(description="Machine-readable issue type")
    field: str | None = Field(default=None, description="Affected field if applicable")
    affected_records: int = Field(description="Number of affected records")
    message: str = Field(description="Human-readable explanation")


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
