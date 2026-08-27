from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import Field
from app.schemas.base import BaseSchema


class AuthorityResponse(BaseSchema):
    id: str
    code: str
    name: str
    jurisdiction_level: str
    state: Optional[str] = None
    website_url: Optional[str] = None


class ApprovalRequirementResponse(BaseSchema):
    id: str
    requirement_type: str
    name: str
    description: Optional[str] = None
    mandatory: bool
    source_reference: str


class ApprovalDependencyResponse(BaseSchema):
    id: str
    approval_id: str
    depends_on_approval_id: str
    depends_on_approval_name: Optional[str] = None
    dependency_type: str
    description: Optional[str] = None


class ApprovalResponse(BaseSchema):
    id: str
    code: str
    name: str
    authority_id: str
    category: str
    description: Optional[str] = None
    validity_period_months: Optional[int] = None
    renewal_required: bool
    inspection_required: bool
    source_reference: str
    authority: Optional[AuthorityResponse] = None
    requirements: List[ApprovalRequirementResponse] = Field(default_factory=list)
    dependencies: List[ApprovalDependencyResponse] = Field(default_factory=list)


class ApprovalIdentificationRequest(BaseSchema):
    business_id: str = Field(..., description="Unique ID of the registered business")
    business_profile_id: Optional[str] = Field(
        None, description="Optional specific profile ID. If omitted, the latest active profile is used."
    )


class IdentifiedApprovalResponse(BaseSchema):
    """Detailed metadata for an identified statutory approval."""

    approval_id: str
    approval_name: str
    authority: Dict[str, Any]  # Contains authority code, name, jurisdiction
    reason: str
    triggering_conditions: List[str]
    required_documents: List[ApprovalRequirementResponse]
    dependencies: List[str]  # Human-readable list of dependency approval names/codes
    inspection_required: bool
    renewal_required: bool
    source_reference: str


class ApprovalIdentificationResult(BaseSchema):
    business_id: str
    business_profile_id: str
    total_approvals: int
    approvals: List[IdentifiedApprovalResponse]
