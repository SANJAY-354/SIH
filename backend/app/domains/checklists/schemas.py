from datetime import datetime
from typing import List, Optional
from pydantic import Field
from app.domains.checklists.models import ChecklistItemStatus
from app.schemas.base import BaseSchema


class ChecklistItemResponse(BaseSchema):
    item_id: str
    approval_id: str
    approval_name: Optional[str] = None
    requirement_type: str
    requirement_name: str
    description: Optional[str] = None
    mandatory: bool
    status: ChecklistItemStatus
    source_reference: str
    comments: Optional[str] = None


class ChecklistGenerateRequest(BaseSchema):
    business_id: str = Field(..., description="Target business unique ID")
    business_profile_id: Optional[str] = Field(
        None, description="Optional specific profile ID. If omitted, the latest active profile is used."
    )


class ChecklistResponse(BaseSchema):
    checklist_id: str
    business_id: str
    business_profile_id: str
    title: str
    status: str
    total_items: int
    mandatory_items: int
    items: List[ChecklistItemResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
