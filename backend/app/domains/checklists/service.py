import logging
from typing import List, Optional
from app.core.errors import EntityNotFoundError
from app.domains.approvals.service import ApprovalService
from app.domains.approvals.schemas import ApprovalIdentificationRequest
from app.domains.businesses.repository import (
    BusinessProfileRepository,
    BusinessRepository,
)
from app.domains.checklists.models import Checklist, ChecklistItem, ChecklistItemStatus
from app.domains.checklists.repository import ChecklistItemRepository, ChecklistRepository
from app.domains.checklists.schemas import (
    ChecklistGenerateRequest,
    ChecklistItemResponse,
    ChecklistResponse,
)

logger = logging.getLogger(__name__)


class ChecklistService:
    def __init__(
        self,
        checklist_repo: ChecklistRepository,
        item_repo: ChecklistItemRepository,
        business_repo: BusinessRepository,
        profile_repo: BusinessProfileRepository,
        approval_service: ApprovalService,
    ):
        self.checklist_repo = checklist_repo
        self.item_repo = item_repo
        self.business_repo = business_repo
        self.profile_repo = profile_repo
        self.approval_service = approval_service

    async def generate_checklist(self, payload: ChecklistGenerateRequest) -> ChecklistResponse:
        # 1. Verify business existence
        biz = await self.business_repo.get_by_id(payload.business_id)
        if not biz:
            raise EntityNotFoundError("Business", payload.business_id)

        # 2. Get profile
        if payload.business_profile_id:
            profile = await self.profile_repo.get_by_id(payload.business_profile_id)
        else:
            profile = await self.profile_repo.get_active_by_business_id(payload.business_id)

        if not profile:
            raise EntityNotFoundError("BusinessProfile for business", payload.business_id)

        # 3. Retrieve or trigger approval identification
        approvals_result = await self.approval_service.identify_approvals(
            ApprovalIdentificationRequest(
                business_id=payload.business_id,
                business_profile_id=profile.id,
            )
        )

        logger.info(
            "Generating checklist from %d identified approvals for business %s",
            approvals_result.total_approvals,
            payload.business_id,
        )

        # 4. Compile checklist items from approval requirements
        checklist_items_data: List[dict] = []
        for appr in approvals_result.approvals:
            for req in appr.required_documents:
                checklist_items_data.append(
                    {
                        "approval_id": appr.approval_id,
                        "requirement_type": req.requirement_type,
                        "requirement_name": req.name,
                        "description": req.description,
                        "mandatory": req.mandatory,
                        "status": ChecklistItemStatus.MISSING.value,
                        "source_reference": req.source_reference,
                        "comments": None,
                    }
                )

        title = f"Compliance & Statutory Approval Checklist - {biz.name} ({profile.industry.title()})"

        # 5. Persist checklist
        saved_checklist = await self.checklist_repo.create_or_replace_checklist(
            business_id=payload.business_id,
            business_profile_id=profile.id,
            title=title,
            items_data=checklist_items_data,
        )

        return self._build_checklist_response(saved_checklist)

    async def get_checklist_for_business(self, business_id: str) -> ChecklistResponse:
        biz = await self.business_repo.get_by_id(business_id)
        if not biz:
            raise EntityNotFoundError("Business", business_id)

        checklist = await self.checklist_repo.get_with_items_by_business_id(business_id)
        if not checklist:
            raise EntityNotFoundError("Active Checklist for business", business_id)

        return self._build_checklist_response(checklist)

    def _build_checklist_response(self, checklist: Checklist) -> ChecklistResponse:
        item_responses: List[ChecklistItemResponse] = []
        mandatory_count = 0

        for item in checklist.items:
            if item.mandatory:
                mandatory_count += 1

            appr_name = item.approval.name if item.approval else None

            item_responses.append(
                ChecklistItemResponse(
                    item_id=item.id,
                    approval_id=item.approval_id,
                    approval_name=appr_name,
                    requirement_type=item.requirement_type,
                    requirement_name=item.requirement_name,
                    description=item.description,
                    mandatory=item.mandatory,
                    status=ChecklistItemStatus(item.status),
                    source_reference=item.source_reference,
                    comments=item.comments,
                )
            )

        return ChecklistResponse(
            checklist_id=checklist.id,
            business_id=checklist.business_id,
            business_profile_id=checklist.business_profile_id,
            title=checklist.title,
            status=checklist.status,
            total_items=len(item_responses),
            mandatory_items=mandatory_count,
            items=item_responses,
            created_at=checklist.created_at,
            updated_at=checklist.updated_at,
        )
