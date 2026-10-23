"""
Institutional / College-Specific Mapping Profile Service.
Stores and retrieves learned mapping profiles based on institution identity
and structural column patterns to achieve high-confidence automatic mapping.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.core.database import async_session_maker
    from app.core.logging import logger
    from app.models.analysis import MappingProfile
except ImportError:
    from backend.app.core.database import async_session_maker
    from backend.app.core.logging import logger
    from backend.app.models.analysis import MappingProfile


class MappingProfileService:
    @classmethod
    async def get_profile_by_institution(cls, institution_name: str, db: AsyncSession | None = None) -> MappingProfile | None:
        if not institution_name or not institution_name.strip():
            return None

        clean_name = institution_name.strip()

        async def _query(session: AsyncSession) -> MappingProfile | None:
            stmt = (
                select(MappingProfile)
                .where(MappingProfile.institution_name.ilike(f"%{clean_name}%"))
                .order_by(MappingProfile.updated_at.desc())
                .limit(1)
            )
            return (await session.execute(stmt)).scalar_one_or_none()

        if db:
            return await _query(db)
        async with async_session_maker() as session:
            return await _query(session)

    @classmethod
    async def find_profile_by_headers(cls, headers: list[str], threshold: float = 0.6, db: AsyncSession | None = None) -> MappingProfile | None:
        """Finds an existing profile whose approved column headers overlap with the uploaded columns."""
        if not headers:
            return None

        clean_headers = {h.strip().lower() for h in headers if h and str(h).strip()}

        async def _match(session: AsyncSession) -> MappingProfile | None:
            stmt = select(MappingProfile).order_by(MappingProfile.updated_at.desc())
            profiles = (await session.execute(stmt)).scalars().all()

            best_profile = None
            best_overlap = 0.0

            for prof in profiles:
                if not prof.column_mappings:
                    continue
                prof_headers = {str(k).strip().lower() for k in prof.column_mappings.keys()}
                overlap_count = len(clean_headers.intersection(prof_headers))
                overlap_ratio = overlap_count / max(len(prof_headers), 1)

                if overlap_ratio >= threshold and overlap_ratio > best_overlap:
                    best_overlap = overlap_ratio
                    best_profile = prof

            return best_profile

        if db:
            return await _match(db)
        async with async_session_maker() as session:
            return await _match(session)

    @classmethod
    async def save_profile(
        cls,
        institution_name: str,
        column_mappings: dict[str, str | None],
        department_aliases: dict[str, str] | None = None,
        salary_unit_conventions: dict[str, str] | None = None,
        profile_name: str = "Default",
        db: AsyncSession | None = None,
    ) -> MappingProfile:
        clean_inst = institution_name.strip() if institution_name else "Generic Institution"
        valid_mappings = {k: v for k, v in column_mappings.items() if v}

        async def _save(session: AsyncSession) -> MappingProfile:
            stmt = select(MappingProfile).where(
                MappingProfile.institution_name.ilike(clean_inst),
                MappingProfile.profile_name == profile_name,
            )
            existing = (await session.execute(stmt)).scalar_one_or_none()

            if existing:
                # Merge new mappings into existing profile
                merged = dict(existing.column_mappings or {})
                merged.update(valid_mappings)
                existing.column_mappings = merged
                if department_aliases:
                    dept_m = dict(existing.department_aliases or {})
                    dept_m.update(department_aliases)
                    existing.department_aliases = dept_m
                if salary_unit_conventions:
                    sal_m = dict(existing.salary_unit_conventions or {})
                    sal_m.update(salary_unit_conventions)
                    existing.salary_unit_conventions = sal_m
                await session.commit()
                await session.refresh(existing)
                logger.info(f"mapping_profile_updated institution='{clean_inst}' fields={len(merged)}")
                return existing
            else:
                profile = MappingProfile(
                    institution_name=clean_inst,
                    profile_name=profile_name,
                    column_mappings=valid_mappings,
                    department_aliases=department_aliases or {},
                    salary_unit_conventions=salary_unit_conventions or {},
                )
                session.add(profile)
                await session.commit()
                await session.refresh(profile)
                logger.info(f"mapping_profile_created institution='{clean_inst}' fields={len(valid_mappings)}")
                return profile

        if db:
            return await _save(db)
        async with async_session_maker() as session:
            return await _save(session)
