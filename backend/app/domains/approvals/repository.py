import json
from typing import List, Optional
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.domains.approvals.models import (
    Approval,
    ApprovalDependency,
    ApprovalRequirement,
    Authority,
    BusinessApproval,
)
from app.repositories.base import BaseRepository


class AuthorityRepository(BaseRepository[Authority]):
    def __init__(self, db: AsyncSession):
        super().__init__(Authority, db)

    async def get_by_code(self, code: str) -> Optional[Authority]:
        stmt = select(Authority).where(Authority.code == code)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


class ApprovalRepository(BaseRepository[Approval]):
    def __init__(self, db: AsyncSession):
        super().__init__(Approval, db)

    async def get_with_details(self, approval_id: str) -> Optional[Approval]:
        stmt = (
            select(Approval)
            .where(Approval.id == approval_id)
            .options(
                selectinload(Approval.authority),
                selectinload(Approval.requirements),
                selectinload(Approval.dependencies).selectinload(ApprovalDependency.depends_on_approval),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_with_details(self) -> List[Approval]:
        stmt = (
            select(Approval)
            .options(
                selectinload(Approval.authority),
                selectinload(Approval.requirements),
                selectinload(Approval.dependencies).selectinload(ApprovalDependency.depends_on_approval),
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


class BusinessApprovalRepository(BaseRepository[BusinessApproval]):
    def __init__(self, db: AsyncSession):
        super().__init__(BusinessApproval, db)

    async def get_by_business_id(self, business_id: str) -> List[BusinessApproval]:
        stmt = (
            select(BusinessApproval)
            .where(BusinessApproval.business_id == business_id)
            .options(
                selectinload(BusinessApproval.approval).selectinload(Approval.authority),
                selectinload(BusinessApproval.approval).selectinload(Approval.requirements),
                selectinload(BusinessApproval.approval).selectinload(Approval.dependencies).selectinload(ApprovalDependency.depends_on_approval),
            )
            .order_by(BusinessApproval.created_at.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def clear_and_save_approvals(
        self,
        business_id: str,
        profile_id: str,
        approvals_data: List[dict],
    ) -> List[BusinessApproval]:
        # Delete existing approvals for this profile
        stmt = delete(BusinessApproval).where(
            BusinessApproval.business_id == business_id,
            BusinessApproval.business_profile_id == profile_id,
        )
        await self.db.execute(stmt)

        created_records: List[BusinessApproval] = []
        for data in approvals_data:
            rec = BusinessApproval(
                business_id=business_id,
                business_profile_id=profile_id,
                approval_id=data["approval_id"],
                rule_id=data["rule_id"],
                reason=data["reason"],
                triggering_conditions=json.dumps(data["triggering_conditions"]),
                status="IDENTIFIED",
            )
            self.db.add(rec)
            created_records.append(rec)

        await self.db.flush()
        return created_records
