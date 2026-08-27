"""Application Lifecycle State Machine for Industrial Statutory Approval workflows."""

from enum import Enum
from typing import Dict, List, Optional, Set
import logging

logger = logging.getLogger(__name__)


class ApplicationState(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    DOCUMENT_REVIEW = "DOCUMENT_REVIEW"
    DEPARTMENT_REVIEW = "DEPARTMENT_REVIEW"
    QUERY_RAISED = "QUERY_RAISED"
    QUERY_RESPONDED = "QUERY_RESPONDED"
    INSPECTION_PENDING = "INSPECTION_PENDING"
    INSPECTION_COMPLETED = "INSPECTION_COMPLETED"
    APPROVAL_PENDING = "APPROVAL_PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CLOSED = "CLOSED"


class WorkflowAction(str, Enum):
    SUBMIT = "SUBMIT"
    START_DOCUMENT_REVIEW = "START_DOCUMENT_REVIEW"
    FORWARD_TO_DEPARTMENT = "FORWARD_TO_DEPARTMENT"
    RAISE_QUERY = "RAISE_QUERY"
    RESPOND_QUERY = "RESPOND_QUERY"
    SCHEDULE_INSPECTION = "SCHEDULE_INSPECTION"
    COMPLETE_INSPECTION = "COMPLETE_INSPECTION"
    FORWARD_FOR_FINAL_APPROVAL = "FORWARD_FOR_FINAL_APPROVAL"
    GRANT_APPROVAL = "GRANT_APPROVAL"
    REJECT_APPLICATION = "REJECT_APPLICATION"
    CLOSE_APPLICATION = "CLOSE_APPLICATION"


# Map: current_state -> { action -> next_state }
TRANSITION_MAP: Dict[ApplicationState, Dict[WorkflowAction, ApplicationState]] = {
    ApplicationState.DRAFT: {
        WorkflowAction.SUBMIT: ApplicationState.SUBMITTED,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.SUBMITTED: {
        WorkflowAction.START_DOCUMENT_REVIEW: ApplicationState.DOCUMENT_REVIEW,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.DOCUMENT_REVIEW: {
        WorkflowAction.FORWARD_TO_DEPARTMENT: ApplicationState.DEPARTMENT_REVIEW,
        WorkflowAction.RAISE_QUERY: ApplicationState.QUERY_RAISED,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.DEPARTMENT_REVIEW: {
        WorkflowAction.RAISE_QUERY: ApplicationState.QUERY_RAISED,
        WorkflowAction.SCHEDULE_INSPECTION: ApplicationState.INSPECTION_PENDING,
        WorkflowAction.FORWARD_FOR_FINAL_APPROVAL: ApplicationState.APPROVAL_PENDING,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.QUERY_RAISED: {
        WorkflowAction.RESPOND_QUERY: ApplicationState.QUERY_RESPONDED,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.QUERY_RESPONDED: {
        WorkflowAction.FORWARD_TO_DEPARTMENT: ApplicationState.DEPARTMENT_REVIEW,
        WorkflowAction.FORWARD_FOR_FINAL_APPROVAL: ApplicationState.APPROVAL_PENDING,
    },
    ApplicationState.INSPECTION_PENDING: {
        WorkflowAction.COMPLETE_INSPECTION: ApplicationState.INSPECTION_COMPLETED,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.INSPECTION_COMPLETED: {
        WorkflowAction.FORWARD_FOR_FINAL_APPROVAL: ApplicationState.APPROVAL_PENDING,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.APPROVAL_PENDING: {
        WorkflowAction.GRANT_APPROVAL: ApplicationState.APPROVED,
        WorkflowAction.REJECT_APPLICATION: ApplicationState.REJECTED,
    },
    ApplicationState.APPROVED: {
        WorkflowAction.CLOSE_APPLICATION: ApplicationState.CLOSED,
    },
    ApplicationState.REJECTED: {
        WorkflowAction.CLOSE_APPLICATION: ApplicationState.CLOSED,
    },
    ApplicationState.CLOSED: {},
}

# Terminal states (no further transitions)
TERMINAL_STATES: Set[ApplicationState] = {
    ApplicationState.APPROVED,
    ApplicationState.REJECTED,
    ApplicationState.CLOSED,
}


class ApplicationStateMachine:
    """Deterministic state machine for industrial approval application workflows."""

    # Class-level alias for direct inspection in tests
    ALLOWED_TRANSITIONS = TRANSITION_MAP

    @classmethod
    def get_allowed_actions(cls, current_state: ApplicationState) -> List[WorkflowAction]:
        return list(TRANSITION_MAP.get(current_state, {}).keys())

    @classmethod
    def can_transition(cls, current_state: ApplicationState, action: WorkflowAction) -> bool:
        return action in TRANSITION_MAP.get(current_state, {})

    @classmethod
    def get_next_state(
        cls, current_state: ApplicationState, action: WorkflowAction
    ) -> Optional[ApplicationState]:
        return TRANSITION_MAP.get(current_state, {}).get(action)

    @classmethod
    def transition(
        cls,
        current_state: ApplicationState,
        action: WorkflowAction,
        performed_by: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> ApplicationState:
        next_state = cls.get_next_state(current_state, action)
        if next_state is None:
            allowed = [a.value for a in cls.get_allowed_actions(current_state)]
            raise ValueError(
                f"Invalid transition from '{current_state.value}' via action '{action.value}'. "
                f"Allowed actions: {allowed}"
            )
        logger.info(
            "Application state transition: %s -> %s via %s (by %s) %s",
            current_state.value,
            next_state.value,
            action.value,
            performed_by or "system",
            f"| {comment}" if comment else "",
        )
        return next_state

    @classmethod
    def is_terminal(cls, state: ApplicationState) -> bool:
        return state in TERMINAL_STATES
