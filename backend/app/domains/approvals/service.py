import json
import logging
from typing import Any, Dict, List, Optional
from app.core.errors import EntityNotFoundError
from app.domains.approvals.models import Approval, ApprovalDependency, BusinessApproval
from app.domains.approvals.repository import (
    ApprovalRepository,
    AuthorityRepository,
    BusinessApprovalRepository,
)
from app.domains.approvals.schemas import (
    ApprovalIdentificationRequest,
    ApprovalIdentificationResult,
    ApprovalRequirementResponse,
    IdentifiedApprovalResponse,
)
from app.domains.businesses.repository import (
    BusinessProfileRepository,
    BusinessRepository,
)
from app.domains.regulations.engine import DeterministicRuleEngine, RuleMatchResult
from app.domains.regulations.repository import RegulatoryRuleRepository

logger = logging.getLogger(__name__)


class ApprovalService:
    def __init__(
        self,
        approval_repo: ApprovalRepository,
        authority_repo: AuthorityRepository,
        business_approval_repo: BusinessApprovalRepository,
        business_repo: BusinessRepository,
        profile_repo: BusinessProfileRepository,
        rule_repo: RegulatoryRuleRepository,
    ):
        self.approval_repo = approval_repo
        self.authority_repo = authority_repo
        self.business_approval_repo = business_approval_repo
        self.business_repo = business_repo
        self.profile_repo = profile_repo
        self.rule_repo = rule_repo

    async def identify_approvals(
        self, payload: ApprovalIdentificationRequest
    ) -> ApprovalIdentificationResult:
        # 1. Verify business existence
        biz = await self.business_repo.get_by_id(payload.business_id)
        if not biz:
            raise EntityNotFoundError("Business", payload.business_id)

        # 2. Retrieve profile
        if payload.business_profile_id:
            profile = await self.profile_repo.get_by_id(payload.business_profile_id)
        else:
            profile = await self.profile_repo.get_active_by_business_id(payload.business_id)

        if not profile:
            raise EntityNotFoundError("BusinessProfile for business", payload.business_id)

        # 3. Construct evaluation payload
        profile_data: Dict[str, Any] = {
            "industry": profile.industry,
            "location_state": profile.location_state,
            "location_district": profile.location_district,
            "project_size": profile.project_size,
            "investment": profile.investment,
            "business_activity": profile.business_activity,
            "hazardous_materials": profile.hazardous_materials,
            "operational_stage": profile.operational_stage,
        }

        # 4. Fetch all active regulatory rules with conditions
        rules = await self.rule_repo.get_all_active_with_conditions()

        # 5. Evaluate strictly using DeterministicRuleEngine
        matched_rules: List[RuleMatchResult] = DeterministicRuleEngine.evaluate_all_rules(
            rules, profile_data
        )

        logger.info(
            "Deterministic Rule Engine evaluated %d rules; %d matched for business %s",
            len(rules),
            len(matched_rules),
            payload.business_id,
        )

        # 6. Deduplicate approvals by approval_id
        unique_matches: Dict[str, Dict[str, Any]] = {}
        for match in matched_rules:
            appr_id = match.approval_id
            if appr_id not in unique_matches:
                unique_matches[appr_id] = {
                    "approval_id": appr_id,
                    "rule_id": match.rule_id,
                    "reasons": [match.reason],
                    "triggering_conditions": list(match.triggering_conditions),
                    "source_reference": match.source_reference,
                }
            else:
                if match.reason not in unique_matches[appr_id]["reasons"]:
                    unique_matches[appr_id]["reasons"].append(match.reason)
                for cond in match.triggering_conditions:
                    if cond not in unique_matches[appr_id]["triggering_conditions"]:
                        unique_matches[appr_id]["triggering_conditions"].append(cond)

        # 7. Persist identified approvals
        db_records_to_save = [
            {
                "approval_id": item["approval_id"],
                "rule_id": item["rule_id"],
                "reason": " | ".join(item["reasons"]),
                "triggering_conditions": item["triggering_conditions"],
            }
            for item in unique_matches.values()
        ]

        await self.business_approval_repo.clear_and_save_approvals(
            business_id=payload.business_id,
            profile_id=profile.id,
            approvals_data=db_records_to_save,
        )

        # 8. Load full approval details to form response
        identified_responses: List[IdentifiedApprovalResponse] = []
        for appr_id, match_info in unique_matches.items():
            approval_obj = await self.approval_repo.get_with_details(appr_id)
            if not approval_obj:
                continue

            authority_dict = {
                "id": approval_obj.authority.id,
                "code": approval_obj.authority.code,
                "name": approval_obj.authority.name,
                "jurisdiction_level": approval_obj.authority.jurisdiction_level,
                "state": approval_obj.authority.state,
                "website_url": approval_obj.authority.website_url,
            }

            req_docs = [
                ApprovalRequirementResponse(
                    id=req.id,
                    requirement_type=req.requirement_type,
                    name=req.name,
                    description=req.description,
                    mandatory=req.mandatory,
                    source_reference=req.source_reference,
                )
                for req in approval_obj.requirements
            ]

            dep_names = [
                f"{dep.depends_on_approval.name} ({dep.depends_on_approval.code}) [{dep.dependency_type}]"
                for dep in approval_obj.dependencies
                if dep.depends_on_approval
            ]

            identified_responses.append(
                IdentifiedApprovalResponse(
                    approval_id=approval_obj.id,
                    approval_name=approval_obj.name,
                    authority=authority_dict,
                    reason=" | ".join(match_info["reasons"]),
                    triggering_conditions=match_info["triggering_conditions"],
                    required_documents=req_docs,
                    dependencies=dep_names,
                    inspection_required=approval_obj.inspection_required,
                    renewal_required=approval_obj.renewal_required,
                    source_reference=approval_obj.source_reference,
                )
            )

        return ApprovalIdentificationResult(
            business_id=payload.business_id,
            business_profile_id=profile.id,
            total_approvals=len(identified_responses),
            approvals=identified_responses,
        )

    async def get_approvals_for_business(self, business_id: str) -> ApprovalIdentificationResult:
        biz = await self.business_repo.get_by_id(business_id)
        if not biz:
            raise EntityNotFoundError("Business", business_id)

        profile = await self.profile_repo.get_active_by_business_id(business_id)
        profile_id = profile.id if profile else ""

        records = await self.business_approval_repo.get_by_business_id(business_id)

        responses: List[IdentifiedApprovalResponse] = []
        for rec in records:
            approval_obj = rec.approval
            if not approval_obj:
                continue

            authority_dict = {
                "id": approval_obj.authority.id,
                "code": approval_obj.authority.code,
                "name": approval_obj.authority.name,
                "jurisdiction_level": approval_obj.authority.jurisdiction_level,
                "state": approval_obj.authority.state,
                "website_url": approval_obj.authority.website_url,
            }

            req_docs = [
                ApprovalRequirementResponse(
                    id=req.id,
                    requirement_type=req.requirement_type,
                    name=req.name,
                    description=req.description,
                    mandatory=req.mandatory,
                    source_reference=req.source_reference,
                )
                for req in approval_obj.requirements
            ]

            dep_names = [
                f"{dep.depends_on_approval.name} ({dep.depends_on_approval.code}) [{dep.dependency_type}]"
                for dep in approval_obj.dependencies
                if dep.depends_on_approval
            ]

            try:
                trig_conds = json.loads(rec.triggering_conditions)
            except Exception:
                trig_conds = [rec.triggering_conditions]

            responses.append(
                IdentifiedApprovalResponse(
                    approval_id=approval_obj.id,
                    approval_name=approval_obj.name,
                    authority=authority_dict,
                    reason=rec.reason,
                    triggering_conditions=trig_conds,
                    required_documents=req_docs,
                    dependencies=dep_names,
                    inspection_required=approval_obj.inspection_required,
                    renewal_required=approval_obj.renewal_required,
                    source_reference=approval_obj.source_reference,
                )
            )

        return ApprovalIdentificationResult(
            business_id=business_id,
            business_profile_id=profile_id,
            total_approvals=len(responses),
            approvals=responses,
        )
