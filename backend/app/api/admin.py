import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.analysis import Lead, User
from app.services.auth import require_admin

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/inquiries")
async def list_inquiries(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[dict]:
    inquiries = (await db.execute(select(Lead).order_by(Lead.created_at.desc()))).scalars().all()
    return [
        {
            "id": str(item.id),
            "name": item.name,
            "official_email": item.official_email,
            "institution": item.institution,
            "designation": item.designation,
            "consent_given": item.consent_given,
            "communication_preference": item.communication_preference,
            "analysis_id": str(item.analysis_id) if item.analysis_id else None,
            "created_at": item.created_at,
        }
        for item in inquiries
    ]
