from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.domains.applications.models import Application, ApplicationTimelineEvent, ApplicationWorkflowStep
from app.repositories.base import BaseRepository


class ApplicationRepository(BaseRepository[Application]):
    def __init__(self, db: AsyncSession):
        super().__init__(Application, db)

    async def get_with_details(self, application_id: str) -> Optional[Application]:
        stmt = (
            select(Application)
            .where(Application.id == application_id)
            .options(
                selectinload(Application.workflow_steps),
                selectinload(Application.timeline_events),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_number(self, application_number: str) -> Optional[Application]:
        stmt = select(Application).where(Application.application_number == application_number)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_business_id(self, business_id: str) -> List[Application]:
        stmt = (
            select(Application)
            .where(Application.business_id == business_id)
            .options(
                selectinload(Application.workflow_steps),
                selectinload(Application.timeline_events),
            )
            .order_by(Application.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


class WorkflowStepRepository(BaseRepository[ApplicationWorkflowStep]):
    def __init__(self, db: AsyncSession):
        super().__init__(ApplicationWorkflowStep, db)

    async def list_by_application(self, application_id: str) -> List[ApplicationWorkflowStep]:
        stmt = (
            select(ApplicationWorkflowStep)
            .where(ApplicationWorkflowStep.application_id == application_id)
            .order_by(ApplicationWorkflowStep.created_at.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


class TimelineEventRepository(BaseRepository[ApplicationTimelineEvent]):
    def __init__(self, db: AsyncSession):
        super().__init__(ApplicationTimelineEvent, db)

    async def list_by_application(self, application_id: str) -> List[ApplicationTimelineEvent]:
        stmt = (
            select(ApplicationTimelineEvent)
            .where(ApplicationTimelineEvent.application_id == application_id)
            .order_by(ApplicationTimelineEvent.created_at.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
