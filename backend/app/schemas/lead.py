import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class LeadCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255, description="Full name of representative")
    official_email: str = Field(
        min_length=5,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
        description="Institutional or official email address",
    )
    institution: str = Field(min_length=2, max_length=255, description="College or university name")
    designation: str = Field(min_length=2, max_length=128, description="Role/designation (e.g. TPO, Dean, Director)")
    analysis_id: uuid.UUID | None = Field(default=None, description="Optional analysis session identifier")
    consent_given: bool = Field(default=True, description="Privacy and data use consent")
    communication_preference: bool = Field(default=True, description="Opt-in to product updates and placement reports")


class LeadResponse(BaseModel):
    id: uuid.UUID
    name: str
    official_email: str
    institution: str
    designation: str
    created_at: datetime
    message: str
