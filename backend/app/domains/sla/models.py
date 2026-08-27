"""
SLA Tracking model.

NOTE: All sla_days values are DEMO / PROTOTYPE configuration only.
They are NOT based on officially gazetted statutory SLA durations.
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


# ---------------------------------------------------------------------------
# DEMO PROTOTYPE SLA CONFIGURATION (values NOT from official gazette sources)
# Thresholds: ON_TIME (<75%), APPROACHING (75%-100%), BREACHED (>100%)
# ---------------------------------------------------------------------------
DEMO_SLA_CONFIG: dict = {
    # approval.code -> prototype_sla_days
    "ENV_CLEARANCE": {"sla_days": 60, "approaching_threshold_pct": 0.75},
    "TNPCB_CTE": {"sla_days": 45, "approaching_threshold_pct": 0.75},
    "HAZ_WASTE_AUTH": {"sla_days": 30, "approaching_threshold_pct": 0.75},
    "RISK_DMP": {"sla_days": 30, "approaching_threshold_pct": 0.75},
    "FIRE_NOC": {"sla_days": 15, "approaching_threshold_pct": 0.75},
    "PESO_LICENSE": {"sla_days": 30, "approaching_threshold_pct": 0.75},
    "FACTORY_PLAN": {"sla_days": 30, "approaching_threshold_pct": 0.75},
    "__DEFAULT__": {"sla_days": 30, "approaching_threshold_pct": 0.75},
}


class SLATracking(Base, UUIDMixin, TimestampMixin):
    """Immutable SLA anchor record created on application submission.

    WARNING: sla_days values are DEMO prototype estimates only.
    Real statutory SLA durations must be sourced from official government
    notifications and gazette orders before use in production.
    """

    __tablename__ = "sla_tracking"

    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True, unique=True
    )
    approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # DEMO value - not from official gazette
    sla_days: Mapped[int] = mapped_column(Integer, nullable=False, comment="DEMO prototype value only")
    approaching_threshold_pct: Mapped[float] = mapped_column(Float, default=0.80, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    deadline: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Populated when application reaches a terminal state
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
