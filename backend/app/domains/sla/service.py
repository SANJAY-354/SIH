from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.sla.models import SLATracking
from app.domains.sla.schemas import SLAMonitoringResponse, SLAStatus


class SLAService:
    """Read-only SLA monitoring service with prototype simulation capabilities.

    Never alters statutory approval decisions or database submission records.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _to_utc(dt: datetime) -> datetime:
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    @classmethod
    def calculate_sla_metrics(
        cls,
        sla_days: int,
        submitted_at: datetime,
        deadline: datetime,
        reference_dt: datetime,
        approaching_threshold_pct: float = 0.75,
    ) -> tuple[float, float, float, SLAStatus, bool]:
        """Core mathematical calculation for SLA metrics.

        Thresholds (DEMO Prototype configuration):
        - ON_TIME: elapsed_pct < 0.75 (less than 75% elapsed)
        - APPROACHING: 0.75 <= elapsed_pct <= 1.00 (75% to 100% elapsed)
        - BREACHED: elapsed_pct > 1.00 (greater than 100% elapsed)
        """
        submitted = cls._to_utc(submitted_at)
        ref = cls._to_utc(reference_dt)
        dead = cls._to_utc(deadline)

        elapsed_secs = (ref - submitted).total_seconds()
        elapsed_days = round(max(elapsed_secs / 86400.0, 0.0), 2)
        remaining_days = round(sla_days - elapsed_days, 2)

        # Elapsed percentage relative to SLA duration
        elapsed_pct = round(elapsed_days / sla_days, 4) if sla_days > 0 else 1.0

        if elapsed_pct > 1.0 or elapsed_days > sla_days or ref > dead:
            status = SLAStatus.BREACHED
            is_breached = True
        elif elapsed_pct >= approaching_threshold_pct:
            status = SLAStatus.APPROACHING
            is_breached = False
        else:
            status = SLAStatus.ON_TIME
            is_breached = False

        return elapsed_days, remaining_days, elapsed_pct, status, is_breached

    async def get_sla(
        self,
        application_id: str,
        application_number: str,
        approval_id: str,
        approval_name: str,
        simulated_elapsed_days: Optional[float] = None,
        simulated_current_time: Optional[datetime] = None,
    ) -> SLAMonitoringResponse:
        """Retrieve real-time SLA metrics (or simulate if demo parameters are passed)."""
        stmt = select(SLATracking).where(SLATracking.application_id == application_id)
        result = await self.db.execute(stmt)
        sla = result.scalar_one_or_none()
        if sla is None:
            raise LookupError(f"No SLA record found for application '{application_id}'.")

        submitted = self._to_utc(sla.submitted_at)
        deadline = self._to_utc(sla.deadline)

        is_simulated = False
        sim_note = None

        # 1. Determine reference point
        if simulated_elapsed_days is not None:
            reference_dt = submitted + timedelta(days=simulated_elapsed_days)
            is_simulated = True
            sim_note = f"SIMULATED: Evaluated at Day {simulated_elapsed_days} of {sla.sla_days}-day SLA window."
        elif simulated_current_time is not None:
            reference_dt = self._to_utc(simulated_current_time)
            is_simulated = True
            sim_note = f"SIMULATED: Evaluated at custom timestamp {reference_dt.isoformat()}."
        elif sla.completed_at:
            reference_dt = self._to_utc(sla.completed_at)
        else:
            reference_dt = datetime.now(timezone.utc)

        # 2. Compute metrics
        elapsed_days, remaining_days, elapsed_pct, status, is_breached = (
            self.calculate_sla_metrics(
                sla_days=sla.sla_days,
                submitted_at=submitted,
                deadline=deadline,
                reference_dt=reference_dt,
                approaching_threshold_pct=sla.approaching_threshold_pct or 0.75,
            )
        )

        return SLAMonitoringResponse(
            application_id=application_id,
            application_number=application_number,
            approval_id=approval_id,
            approval_name=approval_name,
            sla_days=sla.sla_days,
            submitted_at=submitted,
            deadline=deadline,
            elapsed_days=elapsed_days,
            remaining_days=remaining_days,
            elapsed_pct=elapsed_pct,
            sla_status=status,
            is_breached=is_breached,
            is_simulated=is_simulated,
            simulated_point_note=sim_note,
            completed_at=sla.completed_at,
        )
