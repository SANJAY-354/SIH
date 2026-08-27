from enum import Enum
import logging
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class WorkflowState(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    ADDITIONAL_INFO_REQUIRED = "ADDITIONAL_INFO_REQUIRED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class WorkflowAction(str, Enum):
    SUBMIT = "SUBMIT"
    ASSIGN_REVIEWER = "ASSIGN_REVIEWER"
    REQUEST_INFO = "REQUEST_INFO"
    PROVIDE_INFO = "PROVIDE_INFO"
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    CANCEL = "CANCEL"


class WorkflowTransition(BaseModel):
    action: WorkflowAction
    from_state: WorkflowState
    to_state: WorkflowState
    comment: Optional[str] = None
    performed_by: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class WorkflowEngine:
    """State machine coordinator for Industrial Approval workflows."""

    ALLOWED_TRANSITIONS: Dict[WorkflowState, Dict[WorkflowAction, WorkflowState]] = {
        WorkflowState.DRAFT: {
            WorkflowAction.SUBMIT: WorkflowState.SUBMITTED,
            WorkflowAction.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.SUBMITTED: {
            WorkflowAction.ASSIGN_REVIEWER: WorkflowState.UNDER_REVIEW,
            WorkflowAction.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.UNDER_REVIEW: {
            WorkflowAction.REQUEST_INFO: WorkflowState.ADDITIONAL_INFO_REQUIRED,
            WorkflowAction.APPROVE: WorkflowState.APPROVED,
            WorkflowAction.REJECT: WorkflowState.REJECTED,
        },
        WorkflowState.ADDITIONAL_INFO_REQUIRED: {
            WorkflowAction.PROVIDE_INFO: WorkflowState.UNDER_REVIEW,
            WorkflowAction.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.APPROVED: {},
        WorkflowState.REJECTED: {},
        WorkflowState.CANCELLED: {},
    }

    @classmethod
    def can_transition(cls, current_state: WorkflowState, action: WorkflowAction) -> bool:
        return action in cls.ALLOWED_TRANSITIONS.get(current_state, {})

    @classmethod
    def get_next_state(
        cls, current_state: WorkflowState, action: WorkflowAction
    ) -> Optional[WorkflowState]:
        return cls.ALLOWED_TRANSITIONS.get(current_state, {}).get(action)

    @classmethod
    def transition(
        cls,
        current_state: WorkflowState,
        action: WorkflowAction,
        performed_by: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> WorkflowTransition:
        next_state = cls.get_next_state(current_state, action)
        if next_state is None:
            raise ValueError(
                f"Invalid workflow transition from state '{current_state.value}' via action '{action.value}'"
            )

        logger.info(
            "Workflow transition: %s -> %s via %s (by %s)",
            current_state.value,
            next_state.value,
            action.value,
            performed_by,
        )

        return WorkflowTransition(
            action=action,
            from_state=current_state,
            to_state=next_state,
            comment=comment,
            performed_by=performed_by,
        )
