from typing import List, Optional
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.domains.checklists.models import Checklist, ChecklistItem
from app.repositories.base import BaseRepository


class ChecklistRepository(BaseRepository[Checklist]):
    def __init__(self, db: AsyncSession):
        super().__init__(Checklist, db)

    async def get_with_items_by_business_id(self, business_id: str) -> Optional[Checklist]:
        stmt = (
            select(Checklist)
            .where(
                Checklist.business_id == business_id,
                Checklist.status == "ACTIVE",
            )
            .options(
                selectinload(Checklist.items).selectinload(ChecklistItem.approval),
            )
            .order_by(Checklist.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def create_or_replace_checklist(
        self,
        business_id: str,
        business_profile_id: str,
        title: str,
        items_data: List[dict],
    ) -> Checklist:
        # Check if active checklist exists, archive previous
        stmt = select(Checklist).where(
            Checklist.business_id == business_id,
            Checklist.status == "ACTIVE",
        )
        existing_res = await self.db.execute(stmt)
        existing_checklists = existing_res.scalars().all()
        for c in existing_checklists:
            c.status = "ARCHIVED"

        new_checklist = Checklist(
            business_id=business_id,
            business_profile_id=business_profile_id,
            title=title,
            status="ACTIVE",
        )
        self.db.add(new_checklist)
        await self.db.flush()

        for item in items_data:
            chk_item = ChecklistItem(
                checklist_id=new_checklist.id,
                approval_id=item["approval_id"],
                requirement_type=item["requirement_type"],
                requirement_name=item["requirement_name"],
                description=item.get("description"),
                mandatory=item.get("mandatory", True),
                status=item.get("status", "MISSING"),
                source_reference=item["source_reference"],
                comments=item.get("comments"),
            )
            self.db.add(chk_item)

        await self.db.flush()
        # Return loaded with items
        return await self.get_with_items_by_business_id(business_id)  # type: ignore


class ChecklistItemRepository(BaseRepository[ChecklistItem]):
    def __init__(self, db: AsyncSession):
        super().__init__(ChecklistItem, db)

    async def update_status(self, item_id: str, status: str, comments: Optional[str] = None) -> Optional[ChecklistItem]:
        return await self.update(item_id, status=status, comments=comments)
