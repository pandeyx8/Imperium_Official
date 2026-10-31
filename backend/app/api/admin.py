import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.analysis import Analysis, Lead, User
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


@router.get("/metrics")
async def get_admin_metrics(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict:
    analysis_count = (await db.execute(select(func.count(Analysis.id)))).scalar_one()
    user_count = (await db.execute(select(func.count(User.id)).where(User.role == "user"))).scalar_one()
    inquiry_count = (await db.execute(select(func.count(Lead.id)))).scalar_one()

    monthly_users = (
        await db.execute(
            select(
                func.to_char(func.date_trunc("month", User.created_at), "YYYY-MM").label("month"),
                func.count(User.id).label("count"),
            )
            .where(User.role == "user")
            .group_by("month")
            .order_by("month")
        )
    ).all()
    institutions = (
        await db.execute(
            select(Lead.institution.label("institution"), func.count(Lead.id).label("count"))
            .group_by(Lead.institution)
            .order_by(func.count(Lead.id).desc())
            .limit(10)
        )
    ).all()
    active_users = (
        await db.execute(
            select(User.name, User.email, func.count(Analysis.id).label("analysis_count"))
            .join(Analysis, Analysis.owner_id == User.id)
            .where(User.role == "user")
            .group_by(User.id)
            .order_by(func.count(Analysis.id).desc())
            .limit(10)
        )
    ).all()

    return {
        "total_analyses": analysis_count,
        "total_users": user_count,
        "total_inquiries": inquiry_count,
        "monthly_users": [{"month": row.month, "count": row.count} for row in monthly_users],
        "top_institutions": [{"institution": row.institution, "count": row.count} for row in institutions],
        "most_active_users": [
            {"name": row.name, "email": row.email, "analysis_count": row.analysis_count}
            for row in active_users
        ],
    }
