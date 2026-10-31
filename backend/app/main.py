from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

try:
    from app.api.admin import router as admin_router
    from app.api.auth import router as auth_router
    from app.api.exports import router as exports_router
    from app.api.health import router as health_router
    from app.api.jobs import router as jobs_router
    from app.api.leads import router as leads_router
    from app.api.mapping import router as mapping_router
    from app.api.narrative import router as narrative_router
    from app.api.results import router as results_router
    from app.api.uploads import router as uploads_router
    from app.api.validation import router as validation_router
    from app.core.config import settings
    from app.core.limiter import limiter
    from app.core.logging import logger
except ImportError:
    from app.api.admin import router as admin_router
    from app.api.auth import router as auth_router
    from app.api.exports import router as exports_router
    from app.api.health import router as health_router
    from app.api.jobs import router as jobs_router
    from app.api.leads import router as leads_router
    from app.api.mapping import router as mapping_router
    from app.api.narrative import router as narrative_router
    from app.api.results import router as results_router
    from app.api.uploads import router as uploads_router
    from app.api.validation import router as validation_router
    from app.core.config import settings
    from app.core.limiter import limiter
    from app.core.logging import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Application startup
    if settings.ADMIN_BOOTSTRAP_EMAIL and settings.ADMIN_BOOTSTRAP_PASSWORD:
        from sqlalchemy import select
        from app.core.database import async_session_maker
        from app.models.analysis import User
        from app.services.auth import hash_password

        async with async_session_maker() as db:
            existing = (
                await db.execute(select(User).where(User.email == settings.ADMIN_BOOTSTRAP_EMAIL.lower()))
            ).scalar_one_or_none()
            if not existing:
                db.add(User(
                    email=settings.ADMIN_BOOTSTRAP_EMAIL.lower(),
                    password_hash=hash_password(settings.ADMIN_BOOTSTRAP_PASSWORD),
                    name=settings.ADMIN_BOOTSTRAP_NAME,
                    role="admin",
                ))
                await db.commit()
            elif existing.role == "admin" and existing.name == "Administrator":
                existing.name = settings.ADMIN_BOOTSTRAP_NAME
                await db.commit()
    logger.info(f"Starting {settings.PROJECT_NAME} (v{settings.VERSION}) in [{settings.APPLICATION_ENV}] environment")
    yield
    # Application shutdown
    logger.info(f"Stopping {settings.PROJECT_NAME}")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# Attach rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Set up CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    return response

# Register health check routes at root (standard for container orchestrators)
app.include_router(health_router)

# Register API v1 routes
app.include_router(health_router, prefix=settings.API_V1_STR)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)
app.include_router(uploads_router, prefix=settings.API_V1_STR)
app.include_router(mapping_router, prefix=settings.API_V1_STR)
app.include_router(validation_router, prefix=settings.API_V1_STR)
app.include_router(results_router, prefix=settings.API_V1_STR)
app.include_router(jobs_router, prefix=settings.API_V1_STR)
app.include_router(leads_router, prefix=settings.API_V1_STR)
app.include_router(narrative_router, prefix=settings.API_V1_STR)
app.include_router(exports_router, prefix=settings.API_V1_STR)


@app.get("/")
async def root():
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": f"{settings.API_V1_STR}/docs",
        "health": "/health",
    }
