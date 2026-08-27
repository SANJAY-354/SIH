from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.domains.regulations.models import Regulation, RegulatoryCondition, RegulatoryRule
from app.repositories.base import BaseRepository


class RegulationRepository(BaseRepository[Regulation]):
    def __init__(self, db: AsyncSession):
        super().__init__(Regulation, db)

    async def get_by_code(self, code: str) -> Optional[Regulation]:
        stmt = select(Regulation).where(Regulation.code == code)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


class RegulatoryRuleRepository(BaseRepository[RegulatoryRule]):
    def __init__(self, db: AsyncSession):
        super().__init__(RegulatoryRule, db)

    async def get_all_active_with_conditions(self) -> List[RegulatoryRule]:
        stmt = (
            select(RegulatoryRule)
            .where(RegulatoryRule.is_active == True)
            .options(
                selectinload(RegulatoryRule.conditions),
                selectinload(RegulatoryRule.regulation),
                selectinload(RegulatoryRule.approval),
            )
            .order_by(RegulatoryRule.priority)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
