import uuid
from datetime import datetime

from pydantic import BaseModel


class StartJobResponse(BaseModel):
    analysis_id: uuid.UUID
    job_id: uuid.UUID
    status: str
    message: str


class JobStatusResponse(BaseModel):
    analysis_id: uuid.UUID
    job_id: uuid.UUID
    status: str
    progress_percentage: int
    current_stage: str
    stage_message: str
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
