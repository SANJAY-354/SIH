from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_db
from app.domains.approvals.repository import (
    ApprovalRepository,
    AuthorityRepository,
    BusinessApprovalRepository,
)
from app.domains.approvals.schemas import (
    ApprovalIdentificationRequest,
    ApprovalIdentificationResult,
)
from app.domains.approvals.service import ApprovalService
from app.domains.businesses.repository import (
    BusinessProfileRepository,
    BusinessRepository,
)
from app.domains.regulations.repository import RegulatoryRuleRepository
from app.schemas.base import ResponseEnvelope

router = APIRouter()


def get_approval_service(db: AsyncSession = Depends(get_async_db)) -> ApprovalService:
    return ApprovalService(
        approval_repo=ApprovalRepository(db),
        authority_repo=AuthorityRepository(db),
        business_approval_repo=BusinessApprovalRepository(db),
        business_repo=BusinessRepository(db),
        profile_repo=BusinessProfileRepository(db),
        rule_repo=RegulatoryRuleRepository(db),
    )


@router.post(
    "/approval-identification",
    response_model=ResponseEnvelope[ApprovalIdentificationResult],
    status_code=status.HTTP_200_OK,
    summary="Identify statutory approvals based on business operational profile",
)
async def identify_approvals(
    payload: ApprovalIdentificationRequest,
    service: ApprovalService = Depends(get_approval_service),
) -> ResponseEnvelope[ApprovalIdentificationResult]:
    result = await service.identify_approvals(payload)
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"Successfully identified {result.total_approvals} applicable statutory approvals.",
    )


@router.get(
    "/approvals/{business_id}",
    response_model=ResponseEnvelope[ApprovalIdentificationResult],
    status_code=status.HTTP_200_OK,
    summary="Retrieve previously identified approvals for a business",
)
async def get_business_approvals(
    business_id: str,
    service: ApprovalService = Depends(get_approval_service),
) -> ResponseEnvelope[ApprovalIdentificationResult]:
    result = await service.get_approvals_for_business(business_id)
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"Retrieved {result.total_approvals} identified approvals.",
    )
