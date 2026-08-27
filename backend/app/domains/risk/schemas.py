from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import Field
from app.schemas.base import BaseSchema


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ContributingFactor(BaseSchema):
    factor: str
    impact: int = Field(..., description="Weight / point contribution to the total risk score")
    explanation: str
    source_data: str = Field(..., description="Exact state/metric variable that triggered this risk factor")


class RiskAssessmentResponse(BaseSchema):
    application_id: str
    application_number: str
    approval_name: str
    risk_score: int = Field(..., ge=0, le=100, description="Normalized composite risk score between 0 and 100")
    risk_level: RiskLevel
    contributing_factors: List[ContributingFactor] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    evaluated_at: datetime
    is_demo_prediction: bool = Field(
        default=True,
        description="Indicates that this evaluation is a prototype decision-support heuristic, not a statistically validated ML model.",
    )
    disclaimer: str = (
        "DEMO PROTOTYPE: This risk score is a deterministic heuristic decision-support tool "
        "designed for demonstration and is not a statistically validated ML prediction."
    )


class RiskExplanationResponse(BaseSchema):
    application_id: str
    application_number: str
    approval_name: str
    risk_score: int
    risk_level: RiskLevel
    summary: str
    contributing_factors: List[ContributingFactor]
    recommended_actions: List[str]
    raw_feature_vector: Dict[str, Any] = Field(default_factory=dict)
    evaluated_at: datetime
    is_demo_prediction: bool = True
