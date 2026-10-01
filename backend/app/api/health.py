from fastapi import APIRouter

try:
    from app.core.config import settings
    from app.core.database import check_database_connection
    from app.schemas.health import HealthResponse, ReadyResponse
except ImportError:
    from backend.app.core.config import settings
    from backend.app.core.database import check_database_connection
    from backend.app.schemas.health import HealthResponse, ReadyResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """
    Liveness probe: verifies that the FastAPI application is up and running.
    Does not expose sensitive environment variables or internals.
    """
    return HealthResponse(
        status="ok",
        service=settings.PROJECT_NAME,
        version=settings.VERSION,
    )


@router.get("/ready", response_model=ReadyResponse)
async def get_ready() -> ReadyResponse:
    """
    Readiness probe: verifies that dependencies required for accepting traffic are accessible.
    Validates PostgreSQL database connection.
    """
    db_ok, db_status = await check_database_connection()

    dependencies = {
        "app": "operational",
        "database": db_status if db_ok else f"unavailable: {db_status}",
    }

    return ReadyResponse(
        status="ready" if db_ok else "not_ready",
        service=settings.PROJECT_NAME,
        dependencies=dependencies,
    )
