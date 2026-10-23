import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class NarrativeInsightsResponse(BaseModel):
    analysis_id: uuid.UUID
    executive_summary: str = Field(
        description="Comprehensive qualitative assessment of overall batch performance"
    )
    institutional_strengths: list[str] = Field(
        default_factory=list,
        description="Key institutional advantages, marquee recruiters, and leading conversion rates",
    )
    vulnerability_areas: list[str] = Field(
        default_factory=list,
        description="Identified risk zones, low-conversion departments, and package skews",
    )
    strategic_recommendations: list[str] = Field(
        default_factory=list,
        description="Actionable strategic recommendations for Placement Cells (NAAC/NIRF accreditation)",
    )
    provider_used: str = Field(
        description="Model provider utilized: gemini, openai, or deterministic_fallback"
    )
    generated_at: datetime = Field(description="Timestamp of report generation")
    disclaimer: str = Field(
        default="Generated strictly from deterministic placement metrics without mathematical computation.",
        description="Compliance notice confirming zero numerical calculation by AI",
    )
