from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import Field
from app.schemas.base import BaseSchema
from app.domains.workflows.state_machine import ApplicationState, WorkflowAction


class ApplicationCreateRequest(BaseSchema):
    business_id: str
    business_profile_id: Optional[str] = None
    approval_id: str
    checklist_id: Optional[str] = None
    applicant_notes: Optional[str] = None


class ApplicationResponse(BaseSchema):
    id: str
    application_number: str
    business_id: str
    business_profile_id: Optional[str] = None
    approval_id: str
    approval_name: Optional[str] = None
    checklist_id: Optional[str] = None
    status: ApplicationState
    current_department_id: Optional[str] = None
    current_department_name: Optional[str] = None
    current_assigned_user: Optional[str] = None
    submitted_at: Optional[datetime] = None
    decided_at: Optional[datetime] = None
    applicant_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    allowed_actions: List[str] = Field(default_factory=list)


class WorkflowStepResponse(BaseSchema):
    step_id: str
    application_id: str
    approval_id: Optional[str] = None
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    status: str
    assigned_user: Optional[str] = None
    action_taken: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    comments: Optional[str] = None
    created_at: datetime


class TimelineEventResponse(BaseSchema):
    event_id: str
    application_id: str
    title: str
    description: Optional[str] = None
    from_status: Optional[str] = None
    to_status: Optional[str] = None
    actor: str
    event_type: str
    created_at: datetime


class ApplicationTimelineResponse(BaseSchema):
    application_id: str
    application_number: str
    current_status: ApplicationState
    events: List[TimelineEventResponse] = Field(default_factory=list)
    total_events: int = 0


class AdvanceApplicationRequest(BaseSchema):
    action: WorkflowAction
    actor: Optional[str] = "system"
    comments: Optional[str] = None
    assigned_user: Optional[str] = None
    department_id: Optional[str] = None


class QueryRequest(BaseSchema):
    query_text: str
    raised_by: Optional[str] = "dept_officer"
    department_id: Optional[str] = None


class QueryRespondRequest(BaseSchema):
    response_text: str
    responded_by: Optional[str] = "applicant"
