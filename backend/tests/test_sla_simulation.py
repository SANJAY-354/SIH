from datetime import datetime, timedelta, timezone
import uuid
import pytest
from httpx import AsyncClient
from app.domains.sla.schemas import SLAStatus
from app.domains.sla.service import SLAService


# ===========================================================================
# 1. Pure Unit Tests for SLA Simulation Calculation (all 4 scenarios)
# ===========================================================================
class TestSLASimulationUnit:
    """Tests the mathematical calculation across Day 0, Day 20, Day 26, Day 31 on a 30-day SLA."""

    @pytest.fixture
    def sla_setup(self):
        submitted = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
        sla_days = 30
        deadline = submitted + timedelta(days=sla_days)
        threshold = 0.75  # 75% demo threshold
        return submitted, sla_days, deadline, threshold

    def test_day_0_scenario_is_on_time(self, sla_setup):
        submitted, sla_days, deadline, threshold = sla_setup
        ref = submitted + timedelta(days=0)

        elapsed_days, remaining_days, elapsed_pct, status, is_breached = (
            SLAService.calculate_sla_metrics(
                sla_days=sla_days,
                submitted_at=submitted,
                deadline=deadline,
                reference_dt=ref,
                approaching_threshold_pct=threshold,
            )
        )

        assert elapsed_days == 0.0
        assert remaining_days == 30.0
        assert elapsed_pct == 0.0
        assert status == SLAStatus.ON_TIME
        assert is_breached is False

    def test_day_20_scenario_is_on_time(self, sla_setup):
        submitted, sla_days, deadline, threshold = sla_setup
        ref = submitted + timedelta(days=20)

        elapsed_days, remaining_days, elapsed_pct, status, is_breached = (
            SLAService.calculate_sla_metrics(
                sla_days=sla_days,
                submitted_at=submitted,
                deadline=deadline,
                reference_dt=ref,
                approaching_threshold_pct=threshold,
            )
        )

        assert elapsed_days == 20.0
        assert remaining_days == 10.0
        assert elapsed_pct == round(20 / 30, 4)  # 0.6667 < 0.75
        assert status == SLAStatus.ON_TIME
        assert is_breached is False

    def test_day_26_scenario_is_approaching(self, sla_setup):
        submitted, sla_days, deadline, threshold = sla_setup
        ref = submitted + timedelta(days=26)

        elapsed_days, remaining_days, elapsed_pct, status, is_breached = (
            SLAService.calculate_sla_metrics(
                sla_days=sla_days,
                submitted_at=submitted,
                deadline=deadline,
                reference_dt=ref,
                approaching_threshold_pct=threshold,
            )
        )

        assert elapsed_days == 26.0
        assert remaining_days == 4.0
        assert elapsed_pct == round(26 / 30, 4)  # 0.8667 (between 0.75 and 1.00)
        assert status == SLAStatus.APPROACHING
        assert is_breached is False

    def test_day_31_scenario_is_breached(self, sla_setup):
        submitted, sla_days, deadline, threshold = sla_setup
        ref = submitted + timedelta(days=31)

        elapsed_days, remaining_days, elapsed_pct, status, is_breached = (
            SLAService.calculate_sla_metrics(
                sla_days=sla_days,
                submitted_at=submitted,
                deadline=deadline,
                reference_dt=ref,
                approaching_threshold_pct=threshold,
            )
        )

        assert elapsed_days == 31.0
        assert remaining_days == -1.0
        assert elapsed_pct == round(31 / 30, 4)  # 1.0333 > 1.00
        assert status == SLAStatus.BREACHED
        assert is_breached is True


# ===========================================================================
# 2. Integration API Tests for SLA Simulation Endpoints
# ===========================================================================
async def _create_and_submit_test_app(async_client: AsyncClient) -> str:
    uid = uuid.uuid4().hex[:8]
    res_biz = await async_client.post(
        "/api/v1/businesses",
        json={"name": f"Chem SLA Demo {uid}", "contact_email": f"sla_{uid}@demo.com"},
    )
    biz_id = res_biz.json()["data"]["id"]

    res_prof = await async_client.post(
        "/api/v1/business-profiles",
        json={
            "business_id": biz_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "business_activity": "Active pharmaceutical intermediate synthesis",
            "hazardous_materials": True,
        },
    )
    profile_id = res_prof.json()["data"]["id"]

    res_ident = await async_client.post(
        "/api/v1/approval-identification",
        json={"business_id": biz_id, "business_profile_id": profile_id},
    )
    # Pick a 30-day approval like Hazardous Waste or Factory Plan
    approval_list = res_ident.json()["data"]["approvals"]
    target_appr = next(
        (a for a in approval_list if "Hazardous Waste" in a["approval_name"]),
        approval_list[0],
    )
    approval_id = target_appr["approval_id"]

    res_app = await async_client.post(
        "/api/v1/applications",
        json={"business_id": biz_id, "approval_id": approval_id, "business_profile_id": profile_id},
    )
    app_id = res_app.json()["data"]["id"]
    await async_client.post(f"/api/v1/applications/{app_id}/submit")
    return app_id


@pytest.mark.asyncio
async def test_api_sla_simulation_all_four_days(async_client: AsyncClient):
    app_id = await _create_and_submit_test_app(async_client)

    # 1. Day 0 Simulation -> ON_TIME
    r0 = await async_client.get(f"/api/v1/applications/{app_id}/sla?simulated_elapsed_days=0")
    assert r0.status_code == 200
    d0 = r0.json()["data"]
    assert d0["is_simulated"] is True
    assert d0["elapsed_days"] == 0.0
    assert d0["sla_status"] == "ON_TIME"
    assert d0["is_breached"] is False

    # 2. Day 20 Simulation -> ON_TIME
    r20 = await async_client.get(f"/api/v1/applications/{app_id}/sla?simulated_elapsed_days=20")
    assert r20.status_code == 200
    d20 = r20.json()["data"]
    assert d20["is_simulated"] is True
    assert d20["elapsed_days"] == 20.0
    assert d20["sla_status"] == "ON_TIME"
    assert d20["is_breached"] is False

    # 3. Day 26 Simulation -> APPROACHING
    r26 = await async_client.get(f"/api/v1/applications/{app_id}/sla?simulated_elapsed_days=26")
    assert r26.status_code == 200
    d26 = r26.json()["data"]
    assert d26["is_simulated"] is True
    assert d26["elapsed_days"] == 26.0
    assert d26["sla_status"] == "APPROACHING"
    assert d26["is_breached"] is False

    # 4. Day 31 Simulation -> BREACHED
    r31 = await async_client.get(f"/api/v1/applications/{app_id}/sla?simulated_elapsed_days=31")
    assert r31.status_code == 200
    d31 = r31.json()["data"]
    assert d31["is_simulated"] is True
    assert d31["elapsed_days"] == 31.0
    assert d31["sla_status"] == "BREACHED"
    assert d31["is_breached"] is True


@pytest.mark.asyncio
async def test_api_sla_simulate_post_endpoint(async_client: AsyncClient):
    app_id = await _create_and_submit_test_app(async_client)

    # POST /api/v1/applications/{id}/sla/simulate with Day 26
    r_post_26 = await async_client.post(
        f"/api/v1/applications/{app_id}/sla/simulate",
        json={"elapsed_days": 26.0},
    )
    assert r_post_26.status_code == 200
    res_26 = r_post_26.json()["data"]
    assert res_26["elapsed_days"] == 26.0
    assert res_26["sla_status"] == "APPROACHING"

    # POST /api/v1/applications/{id}/sla/simulate with Day 31
    r_post_31 = await async_client.post(
        f"/api/v1/applications/{app_id}/sla/simulate",
        json={"elapsed_days": 31.0},
    )
    assert r_post_31.status_code == 200
    res_31 = r_post_31.json()["data"]
    assert res_31["elapsed_days"] == 31.0
    assert res_31["sla_status"] == "BREACHED"
    assert res_31["is_breached"] is True

    # Regular GET without simulation should reflect real-time (Day 0)
    r_real = await async_client.get(f"/api/v1/applications/{app_id}/sla")
    assert r_real.status_code == 200
    real_data = r_real.json()["data"]
    assert real_data["is_simulated"] is False
    assert real_data["sla_status"] == "ON_TIME"
