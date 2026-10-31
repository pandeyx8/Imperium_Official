from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.core.config import settings
    from app.core.database import get_db
    from app.core.limiter import limiter
    from app.core.logging import logger
    from app.models.analysis import Analysis, AnalysisFile, AnalysisStatus, User
    from app.schemas.upload import UploadResponse
    from app.services.auth import get_optional_user
    from app.services.storage import storage_service
except ImportError:
    from app.core.config import settings
    from app.core.database import get_db
    from app.core.limiter import limiter
    from app.core.logging import logger
    from app.models.analysis import Analysis, AnalysisFile, AnalysisStatus, User
    from app.schemas.upload import UploadResponse
    from app.services.auth import get_optional_user
    from app.services.storage import storage_service

router = APIRouter(prefix="/uploads", tags=["Uploads"])

ALLOWED_EXTENSIONS = {".xlsx", ".csv"}


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    title: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> UploadResponse:
    """
    Accepts XLSX or CSV placement spreadsheet uploads.
    Validates extension, magic byte signatures, size limits, and non-emptiness.
    Stores file securely and creates an Analysis session in PostgreSQL.
    """
    original_filename = Path(file.filename or "unknown.xlsx").name
    ext = Path(original_filename).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Supported formats are: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    # Read file content safely
    content = await file.read()
    file_size = len(content)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )

    if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
        max_mb = settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {max_mb} MB.",
        )

    # Magic-byte signature verification
    if ext == ".xlsx" and not content.startswith(b"PK"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid XLSX file: missing valid Excel archive signature.",
        )

    # Save to storage abstraction
    saved_path, file_hash, _ = await storage_service.save_file(original_filename, content)

    # Create Analysis record
    analysis_title = title.strip() if title and title.strip() else f"Placement Analysis - {original_filename}"
    analysis = Analysis(
        title=analysis_title,
        status=AnalysisStatus.UPLOADED,
        owner_id=current_user.id if current_user else None,
    )
    db.add(analysis)
    await db.flush()  # populate analysis.id

    # Create AnalysisFile record
    analysis_file = AnalysisFile(
        analysis_id=analysis.id,
        original_filename=original_filename,
        file_path=saved_path,
        file_size=file_size,
        mime_type=file.content_type or "application/octet-stream",
        file_hash=file_hash,
    )
    db.add(analysis_file)
    await db.commit()
    await db.refresh(analysis)
    await db.refresh(analysis_file)

    logger.info(f"analysis_created analysis_id={analysis.id} file_type={ext} file_size={file_size}")

    return UploadResponse(
        analysis_id=analysis.id,
        status=analysis.status.value,
        file_id=analysis_file.id,
        filename=analysis_file.original_filename,
        file_size=analysis_file.file_size,
        mime_type=analysis_file.mime_type,
        created_at=analysis_file.created_at,
    )
