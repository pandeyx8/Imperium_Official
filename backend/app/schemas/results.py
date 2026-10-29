import uuid

from pydantic import BaseModel, Field


class OverviewKPIs(BaseModel):
    total_students: int
    eligible_students: int
    eligibility_determinable: bool
    eligibility_note: str | None = None
    placed_students: int
    unplaced_students: int
    placement_percentage: float
    placed_with_package_count: int
    average_package: float | None = None
    median_package: float | None = None
    highest_package: float | None = None
    lowest_package: float | None = None


class TopRecruiterItem(BaseModel):
    company_name: str
    hires_count: int


class TopStudentItem(BaseModel):
    student_name: str | None = None
    student_identifier: str | None = None
    department: str | None = None
    company_name: str | None = None
    package_value: float


class DepartmentMetric(BaseModel):
    department: str
    total_students: int
    placed_students: int
    unplaced_students: int
    placement_percentage: float
    placed_with_package_count: int
    average_package: float | None = None
    median_package: float | None = None
    highest_package: float | None = None
    lowest_package: float | None = None
    top_recruiters: list[TopRecruiterItem] = Field(default_factory=list)


class RecruiterMetric(BaseModel):
    company_name: str
    hires_count: int
    placement_contribution_pct: float
    average_package: float | None = None
    highest_package: float | None = None
    departments_hired_from: list[str] = Field(default_factory=list)


class PeriodTrendItem(BaseModel):
    period: str
    total_students: int
    placed_students: int
    placement_percentage: float
    average_package: float | None = None
    highest_package: float | None = None


class TrendAnalysisResult(BaseModel):
    is_available: bool
    reason: str | None = None
    periods: list[PeriodTrendItem] = Field(default_factory=list)


class MissingDataField(BaseModel):
    field: str
    missing_count: int
    present_count: int
    coverage_percentage: float


class AnomalyItem(BaseModel):
    id: str
    category: str
    description: str
    affected_value: str | None = None
    student_reference: str | None = None


class AnalysisResultsResponse(BaseModel):
    analysis_id: uuid.UUID
    title: str
    status: str
    kpis: OverviewKPIs
    departments: list[DepartmentMetric]
    recruiters: list[RecruiterMetric]
    trend_analysis: TrendAnalysisResult
    missing_data_summary: list[MissingDataField]
    anomalies: list[AnomalyItem]
