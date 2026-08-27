from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.businesses.models import Business, BusinessProfile
from app.repositories.base import BaseRepository


class BusinessRepository(BaseRepository[Business]):
    def __init__(self, db: AsyncSession):
        super().__init__(Business, db)

    async def get_by_registration_number(self, reg_no: str) -> Optional[Business]:
        stmt = select(Business).where(Business.registration_number == reg_no)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


class BusinessProfileRepository(BaseRepository[BusinessProfile]):
    def __init__(self, db: AsyncSession):
        super().__init__(BusinessProfile, db)

    async def get_active_by_business_id(self, business_id: str) -> Optional[BusinessProfile]:
        stmt = (
            select(BusinessProfile)
            .where(
                BusinessProfile.business_id == business_id,
                BusinessProfile.is_active == True,
            )
            .order_by(BusinessProfile.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()
