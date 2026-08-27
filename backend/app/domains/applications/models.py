"""
Application lifecycle, workflow step, and timeline event models.

DEMO prototype data:
  - Department codes, names, and officer assignments are fictional placeholders.
"""

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


# ---------------------------------------------------------------------------
# DEMO Department Configuration (not from official government data)
# ---------------------------------------------------------------------------
DEMO_DEPARTMENTS: dict = {
    "DEPT_MOEFCC_IA": {
        "name": "MoEFCC - Impact Assessment Division",
        "authority_code": "MOEFCC",
        "default_officer": "IAD Desk Officer",
    },
    "DEPT_TNPCB_CONSENT": {
        "name": "TNPCB - Consent Management Unit",
        "authority_code": "TNPCB",
        "default_officer": "TNPCB Consent Officer",
    },
    "DEPT_PESO_EXPLOSIVES": {
        "name": "PESO - Hazardous Chemicals Licensing Division",
        "authority_code": "PESO",
        "default_officer": "PESO Licensing Officer",
    },
    "DEPT_FIRE_SAFETY": {
        "name": "Tamil Nadu Fire & Rescue Services - NOC Cell",
        "authority_code": "TNFRS",
        "default_officer": "Fire Safety Inspector",
    },
    "DEPT_DISH_SAFETY": {
        "name": "DISH - Factory Plan Approval Unit",
        "authority_code": "DISH",
        "default_officer": "DISH Safety Engineer",
    },
    "DEPT_DEFAULT": {
        "name": "Regulatory Affairs Desk",
        "authority_code": "GENERIC",
        "default_officer": "Duty Officer",
    },
}

# approval.code -> department_id
APPROVAL_DEPARTMENT_MAP: dict = {
    "ENV_CLEARANCE": "DEPT_MOEFCC_IA",
    "TNPCB_CTE": "DEPT_TNPCB_CONSENT",
    "HAZ_WASTE_AUTH": "DEPT_TNPCB_CONSENT",
    "RISK_DMP": "DEPT_DISH_SAFETY",
    "FIRE_NOC": "DEPT_FIRE_SAFETY",
    "PESO_LICENSE": "DEPT_PESO_EXPLOSIVES",
    "FACTORY_PLAN": "DEPT_DISH_SAFETY",
}


class Application(Base, UUIDMixin, TimestampMixin):
    """Statutory approval application lifecycle record."""

    __tablename__ = "applications"

    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    business_profile_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="SET NULL"), nullable=True
    )
    approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    checklist_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("checklists.id", ondelete="SET NULL"), nullable=True
    )
    application_number: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    status: Mapped[str] = mapped_column(String(50), default="DRAFT", nullable=False, index=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    applicant_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    current_department_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    current_assigned_user: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    workflow_steps: Mapped[List["ApplicationWorkflowStep"]] = relationship(
        "ApplicationWorkflowStep", back_populates="application", cascade="all, delete-orphan",
        order_by="ApplicationWorkflowStep.created_at"
    )
    timeline_events: Mapped[List["ApplicationTimelineEvent"]] = relationship(
        "ApplicationTimelineEvent", back_populates="application", cascade="all, delete-orphan",
        order_by="ApplicationTimelineEvent.created_at"
    )


class ApplicationWorkflowStep(Base, UUIDMixin, TimestampMixin):
    """One step (processing stage) in an application's lifecycle."""

    __tablename__ = "application_workflow_steps"

    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    approval_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True
    )
    department_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    department_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    assigned_user: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    action_taken: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Relationships
    application: Mapped["Application"] = relationship("Application", back_populates="workflow_steps")


class ApplicationTimelineEvent(Base, UUIDMixin):
    """Chronological frontend-ready timeline event for an application."""

    __tablename__ = "application_timeline_events"

    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    from_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    to_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    actor: Mapped[str] = mapped_column(String(255), default="system", nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), default="STATUS_CHANGE", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    application: Mapped["Application"] = relationship("Application", back_populates="timeline_events")
