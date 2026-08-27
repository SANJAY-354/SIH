from datetime import datetime
from typing import List, Optional
from pydantic import Field
from app.schemas.base import BaseSchema


class RegulatoryConditionBase(BaseSchema):
    field_name: str = Field(..., description="Target profile attribute")
    operator: str = Field(
        ...,
        description="Operator: EQUALS, NOT_EQUALS, IN, CONTAINS, GREATER_THAN_EQUAL, LESS_THAN_EQUAL, IS_TRUE, IS_FALSE",
    )
    expected_value: str = Field(..., description="Expected value for predicate")


class RegulatoryConditionResponse(RegulatoryConditionBase):
    id: str
    rule_id: str
    created_at: datetime
    updated_at: datetime


class RegulatoryRuleBase(BaseSchema):
    rule_id: str
    regulation_id: str
    approval_id: str
    name: str
    description: Optional[str] = None
    reason: str
    source_reference: str
    priority: int = 100
    version: str = "1.0.0"
    is_active: bool = True


class RegulatoryRuleResponse(RegulatoryRuleBase):
    id: str
    conditions: List[RegulatoryConditionResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class RegulationBase(BaseSchema):
    code: str
    title: str
    description: Optional[str] = None
    jurisdiction: str = "NATIONAL"
    state: Optional[str] = None
    version: str = "1.0.0"
    source_reference: str
    is_active: bool = True


class RegulationResponse(RegulationBase):
    id: str
    created_at: datetime
    updated_at: datetime
