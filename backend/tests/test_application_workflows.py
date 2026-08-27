"""
Integration and unit tests for Application Workflow & SLA Monitoring module.
"""

import uuid
import pytest
from httpx import AsyncClient
from app.domains.workflows.state_machine import ApplicationState, ApplicationStateMachine, WorkflowAction


# ---------------------------------------------------------------------------
# State Machine Unit Tests
# ---------------------------------------------------------------------------
class TestApplicationStateMachine:
    def test_draft_can_submit(self):
        assert ApplicationStateMachine.can_transition(ApplicationState.DRAFT, WorkflowAction.SUBMIT)

    def test_draft_cannot_skip_to_approved(self):
        assert not ApplicationStateMachine.can_transition(ApplicationState.DRAFT, WorkflowAction.GRANT_APPROVAL)

    def test_submitted_transitions_to_document_review(self):
        next_state = ApplicationStateMachine.transition(
            ApplicationState.SUBMITTED, WorkflowAction.START_DOCUMENT_REVIEW
        )
        assert next_state == ApplicationState.DOCUMENT_REVIEW

    def test_query_raised_responds_to_query_responded(self):
        next_state = ApplicationStateMachine.transition(
            ApplicationState.QUERY_RAISED, WorkflowAction.RESPOND_QUERY
        )
        assert next_state == ApplicationState.QUERY_RESPONDED

    def test_approved_is_terminal(self):
        assert ApplicationStateMachine.is_terminal(ApplicationState.APPROVED)
        assert ApplicationStateMachine.is_terminal(ApplicationState.REJECTED)
        assert ApplicationStateMachine.is_terminal(ApplicationState.CLOSED)
        assert not ApplicationStateMachine.is_terminal(ApplicationState.DEPARTMENT_REVIEW)

    def test_invalid_transition_raises(self):
        with pytest.raises(ValueError):
            ApplicationStateMachine.transition(
                ApplicationState.APPROVED, WorkflowAction.SUBMIT
            )

    def test_all_states_reachable(self):
        """Verify every state has at least one entry path (except DRAFT which is initial)."""
        reachable = set()
        for src_transitions in ApplicationStateMachine.ALLOWED_TRANSITIONS.items():
            _, action_map = src_transitions[0], src_transitions[1]
            for next_state in action_map.values():
                reachable.add(next_state)
        # DRAFT is initial (not reached by any transition), all others must be reachable
        all_non_draft = {s for s in ApplicationState if s != ApplicationState.DRAFT}
        assert all_non_draft.issubset(reachable), f"Unreachable states: {all_non_draft - reachable}"


# ---------------------------------------------------------------------------
# Integration Tests (end-to-end API flows)
# ---------------------------------------------------------------------------
async def _setup_business_and_approval(async_client: AsyncClient) -> tuple[str, str, str, str]:
    """Helper: Register business + profile, trigger approval identification, return IDs."""
    uid = uuid.uuid4().hex[:8]
    biz_name = f"Kaveri Chemicals {uid}"

    res_biz = await async_client.post(
        "/api/v1/businesses",
        json={"name": biz_name, "legal_name": f"{biz_name} Pvt Ltd", "contact_email": f"kav_{uid}@demo.com"},
    )
    assert res_biz.status_code == 201
    biz_id = res_biz.json()["data"]["id"]

    res_prof = await async_client.post(
        "/api/v1/business-profiles",
        json={
            "business_id": biz_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "business_activity": "Specialty polymer synthesis",
            "hazardous_materials": True,
            "operational_stage": "pre-construction",
        },
    )
    assert res_prof.status_code == 201
    profile_id = res_prof.json()["data"]["id"]

    # Trigger approval identification
    res_ident = await async_client.post(
        "/api/v1/approval-identification",
        json={"business_id": biz_id, "business_profile_id": profile_id},
    )
    assert res_ident.status_code == 200
    approval_list = res_ident.json()["data"]["approvals"]
    assert len(approval_list) > 0

    env_approval = next(
        (a for a in approval_list if "Environmental Clearance" in a["approval_name"]),
        approval_list[0],
    )
    approval_id = env_approval["approval_id"]

    return biz_id, profile_id, approval_id, biz_name


@pytest.mark.asyncio
async def test_create_application_in_draft(async_client: AsyncClient):
    biz_id, profile_id, approval_id, _ = await _setup_business_and_approval(async_client)

    res = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id, "business_profile_id": profile_id},
    )
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["status"] == "DRAFT"
    assert data["business_id"] == biz_id
    assert data["application_number"].startswith("APP-")
    assert "SUBMIT" in data["allowed_actions"]


@pytest.mark.asyncio
async def test_submit_application_initializes_sla(async_client: AsyncClient):
    biz_id, profile_id, approval_id, _ = await _setup_business_and_approval(async_client)

    create_res = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id},
    )
    assert create_res.status_code == 201
    app_id = create_res.json()["data"]["id"]

    # Submit
    submit_res = await async_client.post(f"/api/v1/applications/{app_id}/submit")
    assert submit_res.status_code == 200
    data = submit_res.json()["data"]
    assert data["status"] == "SUBMITTED"
    assert data["submitted_at"] is not None

    # SLA should now be initialized
    sla_res = await async_client.get(f"/api/v1/applications/{app_id}/sla")
    assert sla_res.status_code == 200
    sla = sla_res.json()["data"]
    assert sla["sla_days"] > 0
    assert sla["elapsed_days"] >= 0
    assert sla["remaining_days"] > 0
    assert sla["sla_status"] in ("ON_TIME", "APPROACHING", "BREACHED")
    assert "DEMO PROTOTYPE" in sla["sla_days_note"]


@pytest.mark.asyncio
async def test_full_workflow_advance_to_approved(async_client: AsyncClient):
    biz_id, profile_id, approval_id, _ = await _setup_business_and_approval(async_client)

    create_res = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id, "business_profile_id": profile_id},
    )
    app_id = create_res.json()["data"]["id"]

    # 1. Submit
    await async_client.post(f"/api/v1/applications/{app_id}/submit")

    # 2. SUBMITTED -> DOCUMENT_REVIEW
    r2 = await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "START_DOCUMENT_REVIEW", "actor": "doc_controller", "comments": "Documents received."},
    )
    assert r2.status_code == 200
    assert r2.json()["data"]["status"] == "DOCUMENT_REVIEW"

    # 3. DOCUMENT_REVIEW -> DEPARTMENT_REVIEW
    r3 = await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "FORWARD_TO_DEPARTMENT", "actor": "doc_controller", "comments": "Documents verified."},
    )
    assert r3.status_code == 200
    assert r3.json()["data"]["status"] == "DEPARTMENT_REVIEW"

    # 4. DEPARTMENT_REVIEW -> INSPECTION_PENDING
    r4 = await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "SCHEDULE_INSPECTION", "actor": "dept_officer", "comments": "Field inspection scheduled."},
    )
    assert r4.status_code == 200
    assert r4.json()["data"]["status"] == "INSPECTION_PENDING"

    # 5. INSPECTION_PENDING -> INSPECTION_COMPLETED
    r5 = await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "COMPLETE_INSPECTION", "actor": "inspector", "comments": "Site inspection satisfactory."},
    )
    assert r5.status_code == 200
    assert r5.json()["data"]["status"] == "INSPECTION_COMPLETED"

    # 6. INSPECTION_COMPLETED -> APPROVAL_PENDING
    r6 = await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "FORWARD_FOR_FINAL_APPROVAL", "actor": "dept_head", "comments": "Recommended for approval."},
    )
    assert r6.status_code == 200
    assert r6.json()["data"]["status"] == "APPROVAL_PENDING"

    # 7. APPROVAL_PENDING -> APPROVED
    r7 = await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "GRANT_APPROVAL", "actor": "authority_commissioner", "comments": "Environmental Clearance granted."},
    )
    assert r7.status_code == 200
    data = r7.json()["data"]
    assert data["status"] == "APPROVED"
    assert data["decided_at"] is not None
    assert data["allowed_actions"] == ["CLOSE_APPLICATION"]


@pytest.mark.asyncio
async def test_query_raise_and_respond_cycle(async_client: AsyncClient):
    biz_id, profile_id, approval_id, _ = await _setup_business_and_approval(async_client)

    create_res = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id},
    )
    app_id = create_res.json()["data"]["id"]

    await async_client.post(f"/api/v1/applications/{app_id}/submit")
    await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "START_DOCUMENT_REVIEW", "actor": "doc_controller"},
    )

    # Raise a query from DOCUMENT_REVIEW
    rq = await async_client.post(
        f"/api/v1/applications/{app_id}/query",
        json={"query_text": "Please provide the latest water table data for the site.", "raised_by": "env_officer"},
    )
    assert rq.status_code == 200
    assert rq.json()["data"]["status"] == "QUERY_RAISED"

    # Respond to query
    rr = await async_client.post(
        f"/api/v1/applications/{app_id}/query/respond",
        json={"response_text": "Water table data attached as Annex 3.", "responded_by": "applicant_env_consultant"},
    )
    assert rr.status_code == 200
    assert rr.json()["data"]["status"] == "QUERY_RESPONDED"


@pytest.mark.asyncio
async def test_timeline_has_all_events(async_client: AsyncClient):
    biz_id, profile_id, approval_id, _ = await _setup_business_and_approval(async_client)

    create_res = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id},
    )
    app_id = create_res.json()["data"]["id"]

    await async_client.post(f"/api/v1/applications/{app_id}/submit")
    await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "START_DOCUMENT_REVIEW", "actor": "doc_controller", "comments": "In document review."},
    )

    tl_res = await async_client.get(f"/api/v1/applications/{app_id}/timeline")
    assert tl_res.status_code == 200
    tl = tl_res.json()["data"]
    assert tl["total_events"] >= 3  # CREATED, SUBMITTED, DOCUMENT_REVIEW
    event_titles = [e["title"] for e in tl["events"]]
    assert any("Created" in t for t in event_titles)
    assert any("Submitted" in t for t in event_titles)
    assert "DRAFT" in tl["events"][0]["to_status"]


@pytest.mark.asyncio
async def test_sla_breached_when_past_deadline(async_client: AsyncClient):
    """Verify that SLA status computes correctly by mocking deadline in the past."""
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from app.domains.sla.models import SLATracking

    biz_id, _, approval_id, _ = await _setup_business_and_approval(async_client)

    create_res = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id},
    )
    app_id = create_res.json()["data"]["id"]
    await async_client.post(f"/api/v1/applications/{app_id}/submit")

    # Manually backdate deadline to simulate breach
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        stmt = select(SLATracking).where(SLATracking.application_id == app_id)
        result = await session.execute(stmt)
        sla = result.scalar_one()
        past = datetime.now(timezone.utc) - timedelta(days=1)
        sla.deadline = past
        sla.submitted_at = past - timedelta(days=sla.sla_days + 5)
        await session.commit()

    sla_res = await async_client.get(f"/api/v1/applications/{app_id}/sla")
    assert sla_res.status_code == 200
    sla_data = sla_res.json()["data"]
    assert sla_data["sla_status"] == "BREACHED"
    assert sla_data["is_breached"] is True


@pytest.mark.asyncio
async def test_invalid_transition_returns_error(async_client: AsyncClient):
    biz_id, _, approval_id, _ = await _setup_business_and_approval(async_client)

    create_res = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id},
    )
    app_id = create_res.json()["data"]["id"]

    # Try to grant approval directly from DRAFT (invalid)
    r = await async_client.post(
        f"/api/v1/applications/{app_id}/advance",
        json={"action": "GRANT_APPROVAL", "actor": "hacker"},
    )
    assert r.status_code == 400
    assert "Invalid transition" in r.json()["error"]["message"]
    # Status must remain DRAFT
    get_r = await async_client.get(f"/api/v1/applications/{app_id}")
    assert get_r.json()["data"]["status"] == "DRAFT"
