from datetime import UTC, datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(default="ok", description="Overall health status of the application")
    service: str = Field(description="Name of the service")
    version: str = Field(description="Application version")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat(),
        description="UTC ISO-8601 timestamp",
    )


class ReadyResponse(BaseModel):
    status: str = Field(description="Readiness status ('ready' or 'not_ready')")
    service: str = Field(description="Name of the service")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat(),
        description="UTC ISO-8601 timestamp",
    )
    dependencies: dict[str, str] = Field(
        default_factory=dict,
        description="Status of dependencies (e.g., database, redis, storage)",
    )
