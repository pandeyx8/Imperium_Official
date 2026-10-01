import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    analysis_id: uuid.UUID = Field(description="UUID of created analysis")
    status: str = Field(description="Current analysis status")
    file_id: uuid.UUID = Field(description="UUID of stored file record")
    filename: str = Field(description="Original filename")
    file_size: int = Field(description="Size in bytes")
    mime_type: str = Field(description="MIME type")
    created_at: datetime = Field(description="Upload timestamp")
