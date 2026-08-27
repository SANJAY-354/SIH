from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_db
from app.domains.approvals.repository import (
    ApprovalRepository,
    AuthorityRepository,
    BusinessApprovalRepository,
)
from app.domains.approvals.service import ApprovalService
from app.domains.businesses.repository import (
    BusinessProfileRepository,
    BusinessRepository,
)
from app.domains.checklists.repository import ChecklistItemRepository, ChecklistRepository
from app.domains.checklists.schemas import (
    ChecklistGenerateRequest,
    ChecklistResponse,
)
from app.domains.checklists.service import ChecklistService
from app.domains.regulations.repository import RegulatoryRuleRepository
from app.schemas.base import ResponseEnvelope

router = APIRouter()


def get_checklist_service(db: AsyncSession = Depends(get_async_db)) -> ChecklistService:
    biz_repo = BusinessRepository(db)
    profile_repo = BusinessProfileRepository(db)
    approval_repo = ApprovalRepository(db)
    authority_repo = AuthorityRepository(db)
    business_approval_repo = BusinessApprovalRepository(db)
    rule_repo = RegulatoryRuleRepository(db)

    approval_service = ApprovalService(
        approval_repo=approval_repo,
        authority_repo=authority_repo,
        business_approval_repo=business_approval_repo,
        business_repo=biz_repo,
        profile_repo=profile_repo,
        rule_repo=rule_repo,
    )

    checklist_repo = ChecklistRepository(db)
    item_repo = ChecklistItemRepository(db)

    return ChecklistService(
        checklist_repo=checklist_repo,
        item_repo=item_repo,
        business_repo=biz_repo,
        profile_repo=profile_repo,
        approval_service=approval_service,
    )


@router.post(
    "/checklists/generate",
    response_model=ResponseEnvelope[ChecklistResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Generate customised compliance checklist from identified approvals",
)
async def generate_checklist(
    payload: ChecklistGenerateRequest,
    service: ChecklistService = Depends(get_checklist_service),
) -> ResponseEnvelope[ChecklistResponse]:
    result = await service.generate_checklist(payload)
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"Generated customised checklist with {result.total_items} compliance items ({result.mandatory_items} mandatory).",
    )


@router.get(
    "/checklists/{business_id}",
    response_model=ResponseEnvelope[ChecklistResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve active customised checklist for a business",
)
async def get_checklist(
    business_id: str,
    service: ChecklistService = Depends(get_checklist_service),
) -> ResponseEnvelope[ChecklistResponse]:
    result = await service.get_checklist_for_business(business_id)
    return ResponseEnvelope(
        success=True,
        data=result,
        message="Retrieved active compliance checklist.",
    )
