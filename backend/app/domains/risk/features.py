from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from app.domains.applications.models import Application, ApplicationWorkflowStep
from app.domains.checklists.models import Checklist, ChecklistItemStatus
from app.domains.sla.models import SLATracking
from app.domains.workflows.state_machine import ApplicationState


@dataclass
class RiskFeatureVector:
    """Consolidated feature representation for application risk scoring."""

    application_id: str
    application_number: str
    approval_name: str
    current_status: str
    # 1. SLA features
    sla_days: int = 30
    elapsed_days: float = 0.0
    remaining_days: float = 30.0
    elapsed_pct: float = 0.0
    is_sla_breached: bool = False
    # 2. Document completeness features
    total_checklist_items: int = 0
    missing_mandatory_docs: int = 0
    invalid_docs: int = 0
    valid_docs: int = 0
    needs_review_docs: int = 0
    document_completeness_pct: float = 1.0
    # 3. Query features
    has_unresolved_query: bool = False
    total_queries_raised: int = 0
    days_in_query_state: float = 0.0
    # 4. Inspection features
    is_inspection_pending: bool = False
    is_inspection_completed: bool = False
    # 5. Department processing features
    days_in_current_stage: float = 0.0
    stage_delay_flag: bool = False

    @property
    def valid_documents(self) -> int:
        return self.valid_docs

    def to_dict(self) -> Dict[str, Any]:
        return {
            "current_status": self.current_status,
            "sla_days": self.sla_days,
            "elapsed_days": self.elapsed_days,
            "remaining_days": self.remaining_days,
            "elapsed_pct": self.elapsed_pct,
            "is_sla_breached": self.is_sla_breached,
            "total_checklist_items": self.total_checklist_items,
            "missing_mandatory_docs": self.missing_mandatory_docs,
            "invalid_docs": self.invalid_docs,
            "valid_docs": self.valid_docs,
            "valid_documents": self.valid_docs,
            "needs_review_docs": self.needs_review_docs,
            "document_completeness_pct": self.document_completeness_pct,
            "has_unresolved_query": self.has_unresolved_query,
            "total_queries_raised": self.total_queries_raised,
            "is_inspection_pending": self.is_inspection_pending,
            "days_in_current_stage": self.days_in_current_stage,
            "stage_delay_flag": self.stage_delay_flag,
        }


class RiskFeatureExtractor:
    """Extracts raw statutory application metrics into a structured feature vector."""

    @staticmethod
    def _to_utc(dt: datetime) -> datetime:
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    @classmethod
    def extract_features(
        cls,
        application: Application,
        approval_name: str,
        sla_tracking: Optional[SLATracking],
        checklist: Optional[Checklist],
        workflow_steps: List[ApplicationWorkflowStep],
        checklist_items: Optional[List[Any]] = None,
        reference_time: Optional[datetime] = None,
    ) -> RiskFeatureVector:
        now = cls._to_utc(reference_time or datetime.now(timezone.utc))

        # 1. Extract SLA metrics
        sla_days = 30
        elapsed_days = 0.0
        remaining_days = 30.0
        elapsed_pct = 0.0
        is_sla_breached = False

        if sla_tracking and sla_tracking.submitted_at:
            sla_days = sla_tracking.sla_days
            sub_at = cls._to_utc(sla_tracking.submitted_at)
            ref_dt = cls._to_utc(sla_tracking.completed_at) if sla_tracking.completed_at else now

            elapsed_secs = (ref_dt - sub_at).total_seconds()
            elapsed_days = round(max(elapsed_secs / 86400.0, 0.0), 2)
            remaining_days = round(sla_days - elapsed_days, 2)
            elapsed_pct = round(elapsed_days / sla_days, 4) if sla_days > 0 else 1.0

            if elapsed_pct > 1.0 or elapsed_days > sla_days:
                is_sla_breached = True

        # 2. Extract Document completeness from actual checklist items
        raw_items = []
        if checklist_items:
            raw_items = checklist_items
        elif checklist and checklist.items:
            raw_items = checklist.items

        # Approval-specific filtering:
        # First find checklist items explicitly linked to this application's approval
        approval_specific_items = [
            i for i in raw_items
            if getattr(i, "approval_id", None) == application.approval_id
        ]

        if approval_specific_items:
            items_to_evaluate = approval_specific_items
        else:
            # Check if there are general business-level items (approval_id is None or empty)
            general_items = [
                i for i in raw_items
                if getattr(i, "approval_id", None) is None
            ]
            if general_items:
                items_to_evaluate = general_items
            else:
                # If all items in the checklist belong to other distinct approvals,
                # do not combine unrelated approval requirements.
                items_to_evaluate = []

        total_items = len(items_to_evaluate)
        missing_count = 0
        invalid_count = 0
        valid_count = 0
        needs_review_count = 0

        for item in items_to_evaluate:
            item_status = getattr(item, "status", "MISSING")
            is_mandatory = getattr(item, "mandatory", True)

            if item_status == ChecklistItemStatus.VALID.value:
                valid_count += 1
            elif item_status == ChecklistItemStatus.INVALID.value:
                invalid_count += 1
            elif item_status == ChecklistItemStatus.NEEDS_REVIEW.value:
                needs_review_count += 1
            elif item_status == ChecklistItemStatus.MISSING.value and is_mandatory:
                missing_count += 1
            elif item_status == ChecklistItemStatus.MISSING.value and not is_mandatory:
                # non-mandatory missing is not counted as missing mandatory
                pass
            elif item_status == ChecklistItemStatus.UPLOADED.value:
                # Uploaded is pending validation
                pass

        completeness_pct = round(valid_count / total_items, 4) if total_items > 0 else 1.0

        # 3. Query metrics
        has_unresolved_query = application.status == ApplicationState.QUERY_RAISED.value
        total_queries = sum(
            1 for s in workflow_steps if s.action_taken == "RAISE_QUERY" or s.status == ApplicationState.QUERY_RAISED.value
        )

        days_in_query = 0.0
        if has_unresolved_query and workflow_steps:
            latest_query_step = next(
                (s for s in reversed(workflow_steps) if s.status == ApplicationState.QUERY_RAISED.value),
                None,
            )
            if latest_query_step and latest_query_step.started_at:
                st_time = cls._to_utc(latest_query_step.started_at)
                days_in_query = round(max((now - st_time).total_seconds() / 86400.0, 0.0), 2)

        # 4. Inspection metrics
        is_inspection_pending = application.status == ApplicationState.INSPECTION_PENDING.value
        is_inspection_completed = any(
            s.status == ApplicationState.INSPECTION_COMPLETED.value for s in workflow_steps
        )

        # 5. Department Stage Delay
        days_in_stage = 0.0
        if workflow_steps:
            latest_step = workflow_steps[-1]
            if latest_step.started_at:
                st_time = cls._to_utc(latest_step.started_at)
                days_in_stage = round(max((now - st_time).total_seconds() / 86400.0, 0.0), 2)

        # Demo heuristic for stage delay: if > 10 days in review without movement
        stage_delay_flag = days_in_stage > 10.0 and application.status in (
            ApplicationState.DOCUMENT_REVIEW.value,
            ApplicationState.DEPARTMENT_REVIEW.value,
        )

        return RiskFeatureVector(
            application_id=application.id,
            application_number=application.application_number,
            approval_name=approval_name,
            current_status=application.status,
            sla_days=sla_days,
            elapsed_days=elapsed_days,
            remaining_days=remaining_days,
            elapsed_pct=elapsed_pct,
            is_sla_breached=is_sla_breached,
            total_checklist_items=total_items,
            missing_mandatory_docs=missing_count,
            invalid_docs=invalid_count,
            valid_docs=valid_count,
            needs_review_docs=needs_review_count,
            document_completeness_pct=completeness_pct,
            has_unresolved_query=has_unresolved_query,
            total_queries_raised=total_queries,
            days_in_query_state=days_in_query,
            is_inspection_pending=is_inspection_pending,
            is_inspection_completed=is_inspection_completed,
            days_in_current_stage=days_in_stage,
            stage_delay_flag=stage_delay_flag,
        )
