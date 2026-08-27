import json
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.domains.documents.models import AuditLog, Document, DocumentValidationResult
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, db: AsyncSession):
        super().__init__(Document, db)

    async def get_with_validation_by_id(self, document_id: str) -> Optional[Document]:
        stmt = (
            select(Document)
            .where(Document.id == document_id)
            .options(
                selectinload(Document.validation_results),
                selectinload(Document.checklist_item),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_business_id(self, business_id: str) -> List[Document]:
        stmt = (
            select(Document)
            .where(Document.business_id == business_id)
            .options(
                selectinload(Document.validation_results),
                selectinload(Document.checklist_item),
            )
            .order_by(Document.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


class DocumentValidationRepository(BaseRepository[DocumentValidationResult]):
    def __init__(self, db: AsyncSession):
        super().__init__(DocumentValidationResult, db)

    async def get_latest_by_document_id(
        self, document_id: str
    ) -> Optional[DocumentValidationResult]:
        stmt = (
            select(DocumentValidationResult)
            .where(DocumentValidationResult.document_id == document_id)
            .order_by(DocumentValidationResult.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, db: AsyncSession):
        super().__init__(AuditLog, db)

    async def log_event(
        self,
        business_id: str,
        entity_type: str,
        entity_id: str,
        action: str,
        actor: str = "system",
        previous_state: Optional[str] = None,
        new_state: Optional[str] = None,
        details: Optional[dict] = None,
    ) -> AuditLog:
        log_entry = AuditLog(
            business_id=business_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            actor=actor,
            previous_state=previous_state,
            new_state=new_state,
            details=json.dumps(details) if details else None,
        )
        self.db.add(log_entry)
        await self.db.flush()
        return log_entry

    async def get_by_business_id(self, business_id: str) -> List[AuditLog]:
        stmt = (
            select(AuditLog)
            .where(AuditLog.business_id == business_id)
            .order_by(AuditLog.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
