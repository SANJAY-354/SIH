"""ApplicationService: orchestrates lifecycle, steps, SLA, timeline, audit logs."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional
import uuid
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import EntityNotFoundError
from app.domains.applications.models import (
    Application,
    ApplicationTimelineEvent,
    ApplicationWorkflowStep,
    APPROVAL_DEPARTMENT_MAP,
    DEMO_DEPARTMENTS,
)
from app.domains.applications.repository import (
    ApplicationRepository,
    TimelineEventRepository,
    WorkflowStepRepository,
)
from app.domains.applications.schemas import (
    AdvanceApplicationRequest,
    ApplicationResponse,
    ApplicationTimelineResponse,
    QueryRequest,
    QueryRespondRequest,
    TimelineEventResponse,
    WorkflowStepResponse,
)
from app.domains.approvals.models import Approval
from app.domains.approvals.repository import ApprovalRepository
from app.domains.checklists.models import Checklist
from app.domains.documents.models import AuditLog
from app.domains.documents.repository import AuditLogRepository
from app.domains.sla.models import DEMO_SLA_CONFIG, SLATracking
from app.domains.sla.schemas import SLAMonitoringResponse
from app.domains.sla.service import SLAService
from app.domains.workflows.state_machine import ApplicationState, ApplicationStateMachine, WorkflowAction

logger = logging.getLogger(__name__)


def _build_application_number(approval_code: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d")
    uid = uuid.uuid4().hex[:6].upper()
    return f"APP-{approval_code}-{ts}-{uid}"


def _get_department_for_approval(approval_code: str) -> tuple[str, str, str]:
    dept_id = APPROVAL_DEPARTMENT_MAP.get(approval_code, "DEPT_DEFAULT")
    dept = DEMO_DEPARTMENTS.get(dept_id, DEMO_DEPARTMENTS["DEPT_DEFAULT"])
    return dept_id, dept["name"], dept["default_officer"]


def _build_application_response(app: Application, approval: Optional[Approval]) -> ApplicationResponse:
    dept_info = DEMO_DEPARTMENTS.get(app.current_department_id or "", {})
    return ApplicationResponse(
        id=app.id,
        application_number=app.application_number,
        business_id=app.business_id,
        business_profile_id=app.business_profile_id,
        approval_id=app.approval_id,
        approval_name=approval.name if approval else None,
        checklist_id=app.checklist_id,
        status=ApplicationState(app.status),
        current_department_id=app.current_department_id,
        current_department_name=dept_info.get("name"),
        current_assigned_user=app.current_assigned_user,
        submitted_at=app.submitted_at,
        decided_at=app.decided_at,
        applicant_notes=app.applicant_notes,
        created_at=app.created_at,
        updated_at=app.updated_at,
        allowed_actions=[
            a.value for a in ApplicationStateMachine.get_allowed_actions(ApplicationState(app.status))
        ],
    )


class ApplicationService:
    def __init__(
        self,
        db: AsyncSession,
        app_repo: ApplicationRepository,
        step_repo: WorkflowStepRepository,
        timeline_repo: TimelineEventRepository,
        approval_repo: ApprovalRepository,
        audit_repo: AuditLogRepository,
    ):
        self.db = db
        self.app_repo = app_repo
        self.step_repo = step_repo
        self.timeline_repo = timeline_repo
        self.approval_repo = approval_repo
        self.audit_repo = audit_repo

    async def _get_approval_or_raise(self, approval_id: str) -> Approval:
        approval = await self.approval_repo.get_with_details(approval_id)
        if not approval:
            raise EntityNotFoundError("Approval", approval_id)
        return approval

    async def _record_timeline(
        self,
        application_id: str,
        title: str,
        description: Optional[str],
        from_status: Optional[str],
        to_status: Optional[str],
        actor: str,
        event_type: str = "STATUS_CHANGE",
    ) -> ApplicationTimelineEvent:
        evt = ApplicationTimelineEvent(
            application_id=application_id,
            title=title,
            description=description,
            from_status=from_status,
            to_status=to_status,
            actor=actor,
            event_type=event_type,
        )
        self.db.add(evt)
        await self.db.flush()
        return evt

    async def _record_audit(
        self,
        business_id: str,
        entity_id: str,
        action: str,
        actor: str,
        prev_state: Optional[str],
        new_state: Optional[str],
        details: Optional[dict] = None,
    ):
        await self.audit_repo.log_event(
            business_id=business_id,
            entity_type="APPLICATION",
            entity_id=entity_id,
            action=action,
            actor=actor,
            previous_state=prev_state,
            new_state=new_state,
            details=details,
        )

    async def _add_workflow_step(
        self,
        application_id: str,
        approval_id: Optional[str],
        status: str,
        action_taken: Optional[str],
        department_id: Optional[str] = None,
        department_name: Optional[str] = None,
        assigned_user: Optional[str] = None,
        comments: Optional[str] = None,
    ) -> ApplicationWorkflowStep:
        now = datetime.now(timezone.utc)
        step = ApplicationWorkflowStep(
            application_id=application_id,
            approval_id=approval_id,
            department_id=department_id,
            department_name=department_name,
            status=status,
            assigned_user=assigned_user,
            action_taken=action_taken,
            started_at=now,
            comments=comments,
        )
        self.db.add(step)
        await self.db.flush()
        return step

    # -----------------------------------------------------------------------
    # Create Application
    # -----------------------------------------------------------------------
    async def create_application(
        self,
        business_id: str,
        approval_id: str,
        business_profile_id: Optional[str] = None,
        checklist_id: Optional[str] = None,
        applicant_notes: Optional[str] = None,
        actor: str = "applicant",
    ) -> ApplicationResponse:
        approval = await self._get_approval_or_raise(approval_id)
        approval_code = approval.code or "APPROVAL"
        app_number = _build_application_number(approval_code)

        dept_id, dept_name, dept_officer = _get_department_for_approval(approval_code)

        if not checklist_id:
            stmt_chk = (
                select(Checklist.id)
                .where(Checklist.business_id == business_id, Checklist.status == "ACTIVE")
                .order_by(Checklist.created_at.desc())
            )
            res_chk = await self.db.execute(stmt_chk)
            active_chk_id = res_chk.scalars().first()
            if active_chk_id:
                checklist_id = active_chk_id

        app = Application(
            business_id=business_id,
            business_profile_id=business_profile_id,
            approval_id=approval_id,
            checklist_id=checklist_id,
            application_number=app_number,
            status=ApplicationState.DRAFT.value,
            applicant_notes=applicant_notes,
            current_department_id=dept_id,
            current_assigned_user=dept_officer,
        )
        self.db.add(app)
        await self.db.flush()

        await self._add_workflow_step(
            application_id=app.id,
            approval_id=approval_id,
            status=ApplicationState.DRAFT.value,
            action_taken="CREATE",
            department_id=dept_id,
            department_name=dept_name,
            assigned_user=actor,
            comments="Application created in draft state.",
        )
        await self._record_timeline(
            application_id=app.id,
            title="Application Created",
            description=f"Application {app_number} created for '{approval.name}'.",
            from_status=None,
            to_status=ApplicationState.DRAFT.value,
            actor=actor,
            event_type="CREATED",
        )
        await self._record_audit(
            business_id=business_id,
            entity_id=app.id,
            action="APPLICATION_CREATED",
            actor=actor,
            prev_state=None,
            new_state=ApplicationState.DRAFT.value,
            details={"application_number": app_number, "approval_id": approval_id},
        )

        return _build_application_response(app, approval)

    # -----------------------------------------------------------------------
    # Submit Application
    # -----------------------------------------------------------------------
    async def submit_application(
        self, application_id: str, actor: str = "applicant"
    ) -> ApplicationResponse:
        app = await self.app_repo.get_with_details(application_id)
        if not app:
            raise EntityNotFoundError("Application", application_id)

        approval = await self._get_approval_or_raise(app.approval_id)
        prev = app.status
        new_state = ApplicationStateMachine.transition(
            ApplicationState(app.status), WorkflowAction.SUBMIT, performed_by=actor, comment="Submission"
        )
        now = datetime.now(timezone.utc)
        app.status = new_state.value
        app.submitted_at = now

        # Initialize SLA
        approval_code = approval.code or "__DEFAULT__"
        sla_cfg = DEMO_SLA_CONFIG.get(approval_code, DEMO_SLA_CONFIG["__DEFAULT__"])
        sla_days = sla_cfg["sla_days"]
        threshold = sla_cfg["approaching_threshold_pct"]
        deadline = now + timedelta(days=sla_days)

        sla_rec = SLATracking(
            application_id=app.id,
            approval_id=app.approval_id,
            sla_days=sla_days,
            approaching_threshold_pct=threshold,
            submitted_at=now,
            deadline=deadline,
        )
        self.db.add(sla_rec)

        await self._add_workflow_step(
            application_id=app.id,
            approval_id=app.approval_id,
            status=new_state.value,
            action_taken=WorkflowAction.SUBMIT.value,
            department_id=app.current_department_id,
            assigned_user=actor,
            comments=f"Application submitted. SLA: {sla_days} days (DEMO). Deadline: {deadline.strftime('%Y-%m-%d')}.",
        )
        await self._record_timeline(
            application_id=app.id,
            title="Application Submitted",
            description=(
                f"Application submitted by {actor}. "
                f"SLA deadline: {deadline.strftime('%Y-%m-%d')} "
                f"({sla_days} days, DEMO prototype)."
            ),
            from_status=prev,
            to_status=new_state.value,
            actor=actor,
            event_type="SUBMITTED",
        )
        await self._record_audit(
            business_id=app.business_id,
            entity_id=app.id,
            action="APPLICATION_SUBMITTED",
            actor=actor,
            prev_state=prev,
            new_state=new_state.value,
            details={"sla_days": sla_days, "deadline": deadline.isoformat()},
        )
        await self.db.flush()
        return _build_application_response(app, approval)

    # -----------------------------------------------------------------------
    # Advance Application through a state transition
    # -----------------------------------------------------------------------
    async def advance_application(
        self, application_id: str, request: AdvanceApplicationRequest
    ) -> ApplicationResponse:
        app = await self.app_repo.get_with_details(application_id)
        if not app:
            raise EntityNotFoundError("Application", application_id)
        approval = await self._get_approval_or_raise(app.approval_id)

        prev = app.status
        actor = request.actor or "system"

        new_state = ApplicationStateMachine.transition(
            ApplicationState(app.status),
            request.action,
            performed_by=actor,
            comment=request.comments,
        )

        app.status = new_state.value

        # If reaching a terminal decision state, set decided_at
        if new_state in (ApplicationState.APPROVED, ApplicationState.REJECTED):
            app.decided_at = datetime.now(timezone.utc)
            # Mark SLA completion
            stmt = select(SLATracking).where(SLATracking.application_id == app.id)
            result = await self.db.execute(stmt)
            sla_rec = result.scalar_one_or_none()
            if sla_rec:
                sla_rec.completed_at = app.decided_at

        # Optionally update department / assigned user
        if request.department_id:
            app.current_department_id = request.department_id
        if request.assigned_user:
            app.current_assigned_user = request.assigned_user

        dept_id = app.current_department_id
        dept_info = DEMO_DEPARTMENTS.get(dept_id or "", {})
        dept_name = dept_info.get("name")

        await self._add_workflow_step(
            application_id=app.id,
            approval_id=app.approval_id,
            status=new_state.value,
            action_taken=request.action.value,
            department_id=dept_id,
            department_name=dept_name,
            assigned_user=request.assigned_user or app.current_assigned_user,
            comments=request.comments,
        )
        await self._record_timeline(
            application_id=app.id,
            title=f"Status Advanced: {new_state.value.replace('_', ' ').title()}",
            description=request.comments or f"Application advanced via action '{request.action.value}'.",
            from_status=prev,
            to_status=new_state.value,
            actor=actor,
        )
        await self._record_audit(
            business_id=app.business_id,
            entity_id=app.id,
            action=f"APPLICATION_{request.action.value}",
            actor=actor,
            prev_state=prev,
            new_state=new_state.value,
            details={"action": request.action.value, "comments": request.comments},
        )
        await self.db.flush()
        return _build_application_response(app, approval)

    # -----------------------------------------------------------------------
    # Raise Query
    # -----------------------------------------------------------------------
    async def raise_query(self, application_id: str, request: QueryRequest) -> ApplicationResponse:
        app = await self.app_repo.get_with_details(application_id)
        if not app:
            raise EntityNotFoundError("Application", application_id)
        approval = await self._get_approval_or_raise(app.approval_id)
        prev = app.status
        actor = request.raised_by or "dept_officer"

        new_state = ApplicationStateMachine.transition(
            ApplicationState(app.status), WorkflowAction.RAISE_QUERY, performed_by=actor
        )
        app.status = new_state.value
        if request.department_id:
            app.current_department_id = request.department_id

        await self._add_workflow_step(
            application_id=app.id,
            approval_id=app.approval_id,
            status=new_state.value,
            action_taken=WorkflowAction.RAISE_QUERY.value,
            department_id=app.current_department_id,
            assigned_user=actor,
            comments=f"QUERY: {request.query_text}",
        )
        await self._record_timeline(
            application_id=app.id,
            title="Query Raised by Department",
            description=f"Query from {actor}: {request.query_text}",
            from_status=prev,
            to_status=new_state.value,
            actor=actor,
            event_type="QUERY_RAISED",
        )
        await self._record_audit(
            business_id=app.business_id,
            entity_id=app.id,
            action="APPLICATION_QUERY_RAISED",
            actor=actor,
            prev_state=prev,
            new_state=new_state.value,
            details={"query_text": request.query_text},
        )
        await self.db.flush()
        return _build_application_response(app, approval)

    # -----------------------------------------------------------------------
    # Respond to Query
    # -----------------------------------------------------------------------
    async def respond_query(self, application_id: str, request: QueryRespondRequest) -> ApplicationResponse:
        app = await self.app_repo.get_with_details(application_id)
        if not app:
            raise EntityNotFoundError("Application", application_id)
        approval = await self._get_approval_or_raise(app.approval_id)
        prev = app.status
        actor = request.responded_by or "applicant"

        new_state = ApplicationStateMachine.transition(
            ApplicationState(app.status), WorkflowAction.RESPOND_QUERY, performed_by=actor
        )
        app.status = new_state.value

        await self._add_workflow_step(
            application_id=app.id,
            approval_id=app.approval_id,
            status=new_state.value,
            action_taken=WorkflowAction.RESPOND_QUERY.value,
            department_id=app.current_department_id,
            assigned_user=actor,
            comments=f"RESPONSE: {request.response_text}",
        )
        await self._record_timeline(
            application_id=app.id,
            title="Query Responded by Applicant",
            description=f"Response from {actor}: {request.response_text}",
            from_status=prev,
            to_status=new_state.value,
            actor=actor,
            event_type="QUERY_RESPONDED",
        )
        await self._record_audit(
            business_id=app.business_id,
            entity_id=app.id,
            action="APPLICATION_QUERY_RESPONDED",
            actor=actor,
            prev_state=prev,
            new_state=new_state.value,
            details={"response_text": request.response_text},
        )
        await self.db.flush()
        return _build_application_response(app, approval)

    # -----------------------------------------------------------------------
    # Get Application
    # -----------------------------------------------------------------------
    async def get_application(self, application_id: str) -> ApplicationResponse:
        app = await self.app_repo.get_with_details(application_id)
        if not app:
            raise EntityNotFoundError("Application", application_id)
        approval = await self._get_approval_or_raise(app.approval_id)
        return _build_application_response(app, approval)

    # -----------------------------------------------------------------------
    # Get Timeline
    # -----------------------------------------------------------------------
    async def get_timeline(self, application_id: str) -> ApplicationTimelineResponse:
        app = await self.app_repo.get_with_details(application_id)
        if not app:
            raise EntityNotFoundError("Application", application_id)
        events = await self.timeline_repo.list_by_application(application_id)
        return ApplicationTimelineResponse(
            application_id=app.id,
            application_number=app.application_number,
            current_status=ApplicationState(app.status),
            events=[
                TimelineEventResponse(
                    event_id=e.id,
                    application_id=e.application_id,
                    title=e.title,
                    description=e.description,
                    from_status=e.from_status,
                    to_status=e.to_status,
                    actor=e.actor,
                    event_type=e.event_type,
                    created_at=e.created_at,
                )
                for e in events
            ],
            total_events=len(events),
        )

    # -----------------------------------------------------------------------
    # Get SLA
    # -----------------------------------------------------------------------
    async def get_sla(
        self,
        application_id: str,
        simulated_elapsed_days: Optional[float] = None,
        simulated_current_time: Optional[datetime] = None,
    ) -> SLAMonitoringResponse:
        app = await self.app_repo.get_by_id(application_id)
        if not app:
            raise EntityNotFoundError("Application", application_id)
        approval = await self._get_approval_or_raise(app.approval_id)
        sla_svc = SLAService(self.db)
        return await sla_svc.get_sla(
            application_id=app.id,
            application_number=app.application_number,
            approval_id=app.approval_id,
            approval_name=approval.name,
            simulated_elapsed_days=simulated_elapsed_days,
            simulated_current_time=simulated_current_time,
        )
