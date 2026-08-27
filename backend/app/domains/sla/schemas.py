from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import Field
from app.schemas.base import BaseSchema


class SLAStatus(str, Enum):
    ON_TIME = "ON_TIME"
    APPROACHING = "APPROACHING"
    BREACHED = "BREACHED"


class SLAMonitoringResponse(BaseSchema):
    application_id: str
    application_number: str
    approval_id: str
    approval_name: str
    # NOTE: sla_days and thresholds are DEMO prototype values, not official government rules
    sla_days: int
    sla_days_note: str = (
        "DEMO PROTOTYPE: This SLA duration and thresholds (<75% ON_TIME, 75-100% APPROACHING, >100% BREACHED) "
        "are demo configurations and not sourced from official government gazette notifications."
    )
    submitted_at: datetime
    deadline: datetime
    elapsed_days: float
    remaining_days: float
    elapsed_pct: float
    sla_status: SLAStatus
    is_breached: bool
    is_simulated: bool = False
    simulated_point_note: Optional[str] = None
    completed_at: Optional[datetime] = None


class SLASimulationRequest(BaseSchema):
    """Parameters to simulate a specific point in the SLA lifecycle without altering database state."""

    elapsed_days: Optional[float] = Field(
        None, ge=0, description="Simulate a specific number of elapsed days from submission"
    )
    simulated_current_time: Optional[datetime] = Field(
        None, description="Simulate a specific timestamp in the SLA lifecycle"
    )
