from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.errors import EntityNotFoundError
from app.domains.applications.models import Application
from app.domains.approvals.models import Approval
from app.domains.checklists.models import Checklist, ChecklistItem
from app.domains.risk.explanation import RiskExplanationEngine
from app.domains.risk.features import RiskFeatureExtractor
from app.domains.risk.schemas import (
    RiskAssessmentResponse,
    RiskExplanationResponse,
)
from app.domains.risk.scoring import DeterministicRiskScorer
from app.domains.sla.models import SLATracking


class RiskAssessmentService:
    """Orchestrates feature extraction, scoring, and explainability for approval delay risks."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _fetch_application_context(self, application_id: str):
        # 1. Fetch application with workflow steps
        stmt_app = (
            select(Application)
            .where(Application.id == application_id)
            .options(
                selectinload(Application.workflow_steps),
            )
        )
        res_app = await self.db.execute(stmt_app)
        application = res_app.scalar_one_or_none()
        if not application:
            raise EntityNotFoundError("Application", application_id)

        # 2. Fetch approval
        stmt_appr = select(Approval).where(Approval.id == application.approval_id)
        res_appr = await self.db.execute(stmt_appr)
        approval = res_appr.scalar_one_or_none()
        approval_name = approval.name if approval else "Statutory Approval"

        # 3. Fetch SLA Tracking
        stmt_sla = select(SLATracking).where(SLATracking.application_id == application_id)
        res_sla = await self.db.execute(stmt_sla)
        sla_tracking = res_sla.scalar_one_or_none()

        # 4. Fetch Checklist and Checklist Items
        checklist = None
        checklist_items = []

        if application.checklist_id:
            stmt_chk = (
                select(Checklist)
                .where(Checklist.id == application.checklist_id)
                .options(selectinload(Checklist.items))
            )
            res_chk = await self.db.execute(stmt_chk)
            checklist = res_chk.scalar_one_or_none()
            if checklist and checklist.items:
                checklist_items = checklist.items

        # If not linked or items empty, look up active checklist for this business
        if not checklist_items:
            stmt_chk = (
                select(Checklist)
                .where(
                    Checklist.business_id == application.business_id,
                    Checklist.status == "ACTIVE",
                )
                .options(selectinload(Checklist.items))
                .order_by(Checklist.created_at.desc())
            )
            res_chk = await self.db.execute(stmt_chk)
            active_chk = res_chk.scalars().first()
            if active_chk:
                checklist = active_chk
                if active_chk.items:
                    checklist_items = active_chk.items

        # If still empty, search any checklist for the business
        if not checklist_items:
            stmt_chk = (
                select(Checklist)
                .where(Checklist.business_id == application.business_id)
                .options(selectinload(Checklist.items))
                .order_by(Checklist.created_at.desc())
            )
            res_chk = await self.db.execute(stmt_chk)
            any_chk = res_chk.scalars().first()
            if any_chk and any_chk.items:
                checklist = any_chk
                checklist_items = any_chk.items

        # If still empty, query ChecklistItem directly joined with Checklist on business_id
        if not checklist_items:
            stmt_items = (
                select(ChecklistItem)
                .join(Checklist, ChecklistItem.checklist_id == Checklist.id)
                .where(Checklist.business_id == application.business_id)
            )
            res_items = await self.db.execute(stmt_items)
            checklist_items = list(res_items.scalars().all())

        return application, approval_name, sla_tracking, checklist, checklist_items

    async def evaluate_application_risk(
        self,
        application_id: str,
        simulated_current_time: Optional[datetime] = None,
        simulated_elapsed_days: Optional[float] = None,
    ) -> RiskAssessmentResponse:
        application, approval_name, sla_tracking, checklist, checklist_items = (
            await self._fetch_application_context(application_id)
        )

        ref_time = simulated_current_time
        if simulated_elapsed_days is not None and sla_tracking and sla_tracking.submitted_at:
            sub_at = RiskFeatureExtractor._to_utc(sla_tracking.submitted_at)
            from datetime import timedelta
            ref_time = sub_at + timedelta(days=simulated_elapsed_days)

        # 1. Extract feature vector
        features = RiskFeatureExtractor.extract_features(
            application=application,
            approval_name=approval_name,
            sla_tracking=sla_tracking,
            checklist=checklist,
            workflow_steps=application.workflow_steps or [],
            checklist_items=checklist_items,
            reference_time=ref_time,
        )

        # 2. Score risk
        risk_score, risk_level, factors = DeterministicRiskScorer.evaluate_risk(features)

        # 3. Generate recommendations
        recommendations = RiskExplanationEngine.generate_recommendations(features, factors)

        eval_time = ref_time or datetime.now(timezone.utc)
        if eval_time.tzinfo is None:
            eval_time = eval_time.replace(tzinfo=timezone.utc)

        return RiskAssessmentResponse(
            application_id=application.id,
            application_number=application.application_number,
            approval_name=approval_name,
            risk_score=risk_score,
            risk_level=risk_level,
            contributing_factors=factors,
            recommended_actions=recommendations,
            evaluated_at=eval_time,
            is_demo_prediction=True,
        )

    async def explain_application_risk(
        self,
        application_id: str,
        simulated_current_time: Optional[datetime] = None,
        simulated_elapsed_days: Optional[float] = None,
    ) -> RiskExplanationResponse:
        application, approval_name, sla_tracking, checklist, checklist_items = (
            await self._fetch_application_context(application_id)
        )

        ref_time = simulated_current_time
        if simulated_elapsed_days is not None and sla_tracking and sla_tracking.submitted_at:
            sub_at = RiskFeatureExtractor._to_utc(sla_tracking.submitted_at)
            from datetime import timedelta
            ref_time = sub_at + timedelta(days=simulated_elapsed_days)

        # 1. Extract feature vector
        features = RiskFeatureExtractor.extract_features(
            application=application,
            approval_name=approval_name,
            sla_tracking=sla_tracking,
            checklist=checklist,
            workflow_steps=application.workflow_steps or [],
            checklist_items=checklist_items,
            reference_time=ref_time,
        )

        # 2. Score risk
        risk_score, risk_level, factors = DeterministicRiskScorer.evaluate_risk(features)

        # 3. Generate recommendations & narrative summary
        recommendations = RiskExplanationEngine.generate_recommendations(features, factors)
        summary = RiskExplanationEngine.generate_narrative_summary(
            features=features,
            risk_score=risk_score,
            risk_level=risk_level,
            factors=factors,
        )

        eval_time = simulated_current_time or datetime.now(timezone.utc)
        if eval_time.tzinfo is None:
            eval_time = eval_time.replace(tzinfo=timezone.utc)

        return RiskExplanationResponse(
            application_id=application.id,
            application_number=application.application_number,
            approval_name=approval_name,
            risk_score=risk_score,
            risk_level=risk_level,
            summary=summary,
            contributing_factors=factors,
            recommended_actions=recommendations,
            raw_feature_vector=features.to_dict(),
            evaluated_at=eval_time,
            is_demo_prediction=True,
        )
