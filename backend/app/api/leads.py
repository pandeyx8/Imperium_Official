from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.core.database import get_db
    from app.core.logging import logger
    from app.models.analysis import Lead, User
    from app.schemas.lead import LeadCreateRequest, LeadResponse
    from app.services.auth import get_optional_user
except ImportError:
    from app.core.database import get_db
    from app.core.logging import logger
    from app.models.analysis import Lead, User
    from app.schemas.lead import LeadCreateRequest, LeadResponse
    from app.services.auth import get_optional_user

router = APIRouter(prefix="/leads", tags=["Institutional Leads"])


@router.post(
    "",
    response_model=LeadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Capture institutional TPO/Dean contact info",
)
async def create_lead(
    payload: LeadCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> LeadResponse:
    """
    Records Dean, TPO, or University Leadership contact interest for enterprise placement intelligence.
    Ensures privacy consent is recorded and attaches to the active analysis session if available.
    """
    lead = Lead(
        name=payload.name,
        official_email=payload.official_email,
        institution=payload.institution,
        designation=payload.designation,
        analysis_id=payload.analysis_id,
        consent_given=payload.consent_given,
        communication_preference=payload.communication_preference,
        source_tool="Placement Excel Analyzer",
        user_id=current_user.id if current_user else None,
    )
    db.add(lead)
    await db.commit()
    await db.refresh(lead)

    logger.info(
        f"captured_lead lead_id={lead.id} institution={lead.institution} analysis_id={lead.analysis_id}"
    )

    return LeadResponse(
        id=lead.id,
        name=lead.name,
        official_email=lead.official_email,
        institution=lead.institution,
        designation=lead.designation,
        created_at=lead.created_at,
        message="Thank you! Your inquiry has been registered. An institutional placement advisor will connect with you.",
    )
