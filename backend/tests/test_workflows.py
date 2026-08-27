import pytest
from app.workflows.engine import (
    WorkflowAction,
    WorkflowEngine,
    WorkflowState,
)


def test_workflow_transitions():
    assert WorkflowEngine.can_transition(WorkflowState.DRAFT, WorkflowAction.SUBMIT)
    assert not WorkflowEngine.can_transition(WorkflowState.DRAFT, WorkflowAction.APPROVE)

    # Valid step progression
    transition1 = WorkflowEngine.transition(
        current_state=WorkflowState.DRAFT,
        action=WorkflowAction.SUBMIT,
        performed_by="engineer@company.com",
    )
    assert transition1.to_state == WorkflowState.SUBMITTED

    transition2 = WorkflowEngine.transition(
        current_state=WorkflowState.SUBMITTED,
        action=WorkflowAction.ASSIGN_REVIEWER,
        performed_by="admin@company.com",
    )
    assert transition2.to_state == WorkflowState.UNDER_REVIEW

    transition3 = WorkflowEngine.transition(
        current_state=WorkflowState.UNDER_REVIEW,
        action=WorkflowAction.APPROVE,
        performed_by="compliance_officer@gov.org",
        comment="All requirements met",
    )
    assert transition3.to_state == WorkflowState.APPROVED


def test_invalid_workflow_transition():
    with pytest.raises(ValueError) as exc:
        WorkflowEngine.transition(
            current_state=WorkflowState.APPROVED,
            action=WorkflowAction.SUBMIT,
        )
    assert "Invalid workflow transition" in str(exc.value)
