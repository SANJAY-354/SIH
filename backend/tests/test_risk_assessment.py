import uuid
from datetime import datetime, timedelta, timezone
from typing import List
from unittest.mock import MagicMock
import pytest
from httpx import AsyncClient
from app.domains.checklists.models import Checklist, ChecklistItem, ChecklistItemStatus
from app.domains.risk.features import RiskFeatureExtractor, RiskFeatureVector
from app.domains.risk.schemas import RiskLevel
from app.domains.risk.scoring import DeterministicRiskScorer


# ===========================================================================
# 1. Pure Unit Tests for Deterministic Risk Scoring (Test G: Existing scoring weights)
# ===========================================================================
class TestRiskScoringUnit:
    def test_low_risk_scenario(self):
        """Clean application: on-time SLA, all documents valid, no queries, no inspection pending."""
        features = RiskFeatureVector(
            application_id="app-1",
            application_number="APP-001",
            approval_name="CTE Consent",
            current_status="DOCUMENT_REVIEW",
            sla_days=30,
            elapsed_days=5.0,
            remaining_days=25.0,
            elapsed_pct=5.0 / 30.0,  # ~16.7% < 75%
            is_sla_breached=False,
            total_checklist_items=3,
            missing_mandatory_docs=0,
            invalid_docs=0,
            valid_docs=3,
            document_completeness_pct=1.0,
            has_unresolved_query=False,
            is_inspection_pending=False,
            days_in_current_stage=2.0,
            stage_delay_flag=False,
        )

        score, level, factors = DeterministicRiskScorer.evaluate_risk(features)
        assert score == 0
        assert level == RiskLevel.LOW
        assert len(factors) == 0

    def test_medium_risk_scenario(self):
        """Single active bottleneck: 1 unresolved query (+20) + missing mandatory doc (+20) = 40 (MEDIUM)."""
        features = RiskFeatureVector(
            application_id="app-2",
            application_number="APP-002",
            approval_name="EIA Clearance",
            current_status="QUERY_RAISED",
            sla_days=30,
            elapsed_days=10.0,
            remaining_days=20.0,
            elapsed_pct=10.0 / 30.0,
            is_sla_breached=False,
            total_checklist_items=2,
            missing_mandatory_docs=1,  # +20
            invalid_docs=0,
            valid_docs=1,
            document_completeness_pct=0.5,
            has_unresolved_query=True,  # +20
            is_inspection_pending=False,
            stage_delay_flag=False,
        )

        score, level, factors = DeterministicRiskScorer.evaluate_risk(features)
        assert score == 40
        assert level == RiskLevel.MEDIUM
        assert len(factors) == 2
        factor_names = [f.factor for f in factors]
        assert "Unresolved Department Query" in factor_names
        assert "Missing Mandatory Documents" in factor_names

    def test_high_risk_scenario_multiple_compounding_factors(self):
        """High risk: SLA >= 75% (+20) + Inspection Pending (+25) + Unresolved Query (+20) + Missing Doc (+20) = 85 (HIGH)."""
        features = RiskFeatureVector(
            application_id="app-3",
            application_number="APP-003",
            approval_name="PESO License",
            current_status="INSPECTION_PENDING",
            sla_days=30,
            elapsed_days=26.0,
            remaining_days=4.0,
            elapsed_pct=26.0 / 30.0,  # 86.7% >= 75% -> +20
            is_sla_breached=False,
            total_checklist_items=2,
            missing_mandatory_docs=1,  # +20
            invalid_docs=0,
            valid_docs=1,
            document_completeness_pct=0.5,
            has_unresolved_query=True,  # +20
            is_inspection_pending=True,  # +25
            stage_delay_flag=False,
        )

        score, level, factors = DeterministicRiskScorer.evaluate_risk(features)
        assert score == 85
        assert level == RiskLevel.HIGH
        assert len(factors) == 4
        assert any(f.impact == 25 for f in factors)
        assert any(f.impact == 20 for f in factors)

    def test_clean_application_no_queries_no_inspection(self):
        """Application in DEPARTMENT_REVIEW with no queries and no inspection."""
        features = RiskFeatureVector(
            application_id="app-4",
            application_number="APP-004",
            approval_name="Factory Plan",
            current_status="DEPARTMENT_REVIEW",
            sla_days=30,
            elapsed_days=12.0,
            remaining_days=18.0,
            elapsed_pct=12.0 / 30.0,  # 40% < 75%
            total_checklist_items=2,
            missing_mandatory_docs=0,
            invalid_docs=0,
            valid_docs=2,
            document_completeness_pct=1.0,
            has_unresolved_query=False,
            is_inspection_pending=False,
            stage_delay_flag=False,
        )

        score, level, factors = DeterministicRiskScorer.evaluate_risk(features)
        assert score == 0
        assert level == RiskLevel.LOW
        assert len(factors) == 0


# ===========================================================================
# 2. Unit Tests for Checklist Feature Extraction (Tests B, C, D, E, F)
# ===========================================================================
class TestChecklistFeatureExtraction:
    def _create_mock_item(self, approval_id: str, status: str, mandatory: bool = True):
        item = MagicMock()
        item.approval_id = approval_id
        item.status = status
        item.mandatory = mandatory
        return item

    def test_scenario_d_complete_checklist(self):
        """Test D: Complete checklist: all items are VALID -> 100% completeness."""
        app = MagicMock(id="app-1", application_number="APP-1", approval_id="appr-1", status="SUBMITTED")
        items = [
            self._create_mock_item("appr-1", ChecklistItemStatus.VALID.value, mandatory=True),
            self._create_mock_item("appr-1", ChecklistItemStatus.VALID.value, mandatory=True),
            self._create_mock_item("appr-1", ChecklistItemStatus.VALID.value, mandatory=False),
        ]

        vec = RiskFeatureExtractor.extract_features(
            application=app,
            approval_name="EC Clearance",
            sla_tracking=None,
            checklist=None,
            workflow_steps=[],
            checklist_items=items,
        )

        assert vec.total_checklist_items == 3
        assert vec.valid_docs == 3
        assert vec.valid_documents == 3
        assert vec.missing_mandatory_docs == 0
        assert vec.invalid_docs == 0
        assert vec.document_completeness_pct == 1.0

    def test_scenario_e_partial_checklist(self):
        """Test E: Partial checklist: 1 VALID, 1 MISSING mandatory, 1 INVALID, 1 NEEDS_REVIEW."""
        app = MagicMock(id="app-2", application_number="APP-2", approval_id="appr-2", status="SUBMITTED")
        items = [
            self._create_mock_item("appr-2", ChecklistItemStatus.VALID.value, mandatory=True),
            self._create_mock_item("appr-2", ChecklistItemStatus.MISSING.value, mandatory=True),
            self._create_mock_item("appr-2", ChecklistItemStatus.INVALID.value, mandatory=True),
            self._create_mock_item("appr-2", ChecklistItemStatus.NEEDS_REVIEW.value, mandatory=True),
        ]

        vec = RiskFeatureExtractor.extract_features(
            application=app,
            approval_name="Consent to Establish",
            sla_tracking=None,
            checklist=None,
            workflow_steps=[],
            checklist_items=items,
        )

        assert vec.total_checklist_items == 4
        assert vec.valid_docs == 1
        assert vec.missing_mandatory_docs == 1
        assert vec.invalid_docs == 1
        assert vec.needs_review_docs == 1
        assert vec.document_completeness_pct == 0.25

    def test_scenario_c_business_with_multiple_approval_types(self):
        """Test C: Business with multiple approvals: risk for Approval A does not count Approval B items."""
        app_a = MagicMock(id="app-a", application_number="APP-A", approval_id="appr-A", status="SUBMITTED")
        items = [
            self._create_mock_item("appr-A", ChecklistItemStatus.VALID.value, mandatory=True),
            self._create_mock_item("appr-A", ChecklistItemStatus.VALID.value, mandatory=True),
            self._create_mock_item("appr-B", ChecklistItemStatus.MISSING.value, mandatory=True),
            self._create_mock_item("appr-B", ChecklistItemStatus.MISSING.value, mandatory=True),
            self._create_mock_item("appr-C", ChecklistItemStatus.INVALID.value, mandatory=True),
        ]

        vec_a = RiskFeatureExtractor.extract_features(
            application=app_a,
            approval_name="Approval A",
            sla_tracking=None,
            checklist=None,
            workflow_steps=[],
            checklist_items=items,
        )

        # Only Approval A's 2 valid items should be counted
        assert vec_a.total_checklist_items == 2
        assert vec_a.valid_docs == 2
        assert vec_a.missing_mandatory_docs == 0
        assert vec_a.invalid_docs == 0
        assert vec_a.document_completeness_pct == 1.0

    def test_scenario_f_no_checklist_safe_fallback(self):
        """Test F: Application with no checklist: safe fallback without crashing."""
        app = MagicMock(id="app-5", application_number="APP-5", approval_id="appr-5", status="SUBMITTED")

        vec = RiskFeatureExtractor.extract_features(
            application=app,
            approval_name="Fire NOC",
            sla_tracking=None,
            checklist=None,
            workflow_steps=[],
            checklist_items=[],
        )

        assert vec.total_checklist_items == 0
        assert vec.valid_docs == 0
        assert vec.missing_mandatory_docs == 0
        assert vec.invalid_docs == 0
        assert vec.document_completeness_pct == 1.0

        score, level, factors = DeterministicRiskScorer.evaluate_risk(vec)
        assert score == 0
        assert level == RiskLevel.LOW


# ===========================================================================
# 3. Integration Tests (Tests A, B, and End-to-End API Flow)
# ===========================================================================
async def _setup_business_with_checklist_and_application(
    async_client: AsyncClient, provide_checklist_id: bool = True
) -> tuple[str, str, str, str]:
    uid = uuid.uuid4().hex[:8]
    biz_name = f"Apex Fine Synthetics {uid}"

    res_biz = await async_client.post(
        "/api/v1/businesses",
        json={"name": biz_name, "legal_name": f"{biz_name} Pvt Ltd", "contact_email": f"apex_{uid}@demo.in"},
    )
    biz_id = res_biz.json()["data"]["id"]

    res_prof = await async_client.post(
        "/api/v1/business-profiles",
        json={
            "business_id": biz_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "business_activity": "Resin intermediate manufacturing",
            "hazardous_materials": True,
        },
    )
    profile_id = res_prof.json()["data"]["id"]

    # 1. Identify approvals
    res_ident = await async_client.post(
        "/api/v1/approval-identification",
        json={"business_id": biz_id, "business_profile_id": profile_id},
    )
    approvals = res_ident.json()["data"]["approvals"]
    approval_id = approvals[0]["approval_id"]

    # 2. Generate customised checklist
    res_chk = await async_client.post(
        "/api/v1/checklists/generate",
        json={"business_id": biz_id, "business_profile_id": profile_id},
    )
    assert res_chk.status_code == 201
    checklist_id = res_chk.json()["data"]["checklist_id"]

    # 3. Create application
    payload = {"business_id": biz_id, "approval_id": approval_id}
    if provide_checklist_id:
        payload["checklist_id"] = checklist_id

    res_app = await async_client.post("/api/v1/applications", json=payload)
    app_id = res_app.json()["data"]["id"]
    created_app_chk_id = res_app.json()["data"]["checklist_id"]

    await async_client.post(f"/api/v1/applications/{app_id}/submit")

    return app_id, biz_id, approval_id, created_app_chk_id


@pytest.mark.asyncio
async def test_application_created_without_checklist_id_auto_links_active_checklist(async_client: AsyncClient):
    """Test A: Application created without checklist_id -> latest active checklist is automatically linked."""
    app_id, biz_id, approval_id, linked_chk_id = await _setup_business_with_checklist_and_application(
        async_client, provide_checklist_id=False
    )
    assert linked_chk_id is not None

    # Risk evaluation should resolve checklist items
    res_exp = await async_client.get(f"/api/v1/applications/{app_id}/risk/explanation")
    assert res_exp.status_code == 200
    raw_fv = res_exp.json()["data"]["raw_feature_vector"]
    assert raw_fv["total_checklist_items"] > 0
    assert raw_fv["missing_mandatory_docs"] > 0


@pytest.mark.asyncio
async def test_api_risk_features_reflect_actual_checklist(async_client: AsyncClient):
    """Test B: Verify that total_checklist_items, missing_mandatory_docs, and completeness_pct are non-zero."""
    app_id, biz_id, approval_id, checklist_id = await _setup_business_with_checklist_and_application(
        async_client, provide_checklist_id=True
    )

    res_exp = await async_client.get(f"/api/v1/applications/{app_id}/risk/explanation")
    assert res_exp.status_code == 200
    data = res_exp.json()["data"]
    raw_fv = data["raw_feature_vector"]

    # The actual generated checklist has items for this approval
    assert raw_fv["total_checklist_items"] > 0
    assert raw_fv["missing_mandatory_docs"] > 0
    assert "document_completeness_pct" in raw_fv
    assert "valid_docs" in raw_fv
    assert "needs_review_docs" in raw_fv

    # Risk evaluation should identify Missing Mandatory Documents
    res_risk = await async_client.get(f"/api/v1/applications/{app_id}/risk")
    assert res_risk.status_code == 200
    risk_data = res_risk.json()["data"]
    factor_names = [f["factor"] for f in risk_data["contributing_factors"]]
    assert "Missing Mandatory Documents" in factor_names
    assert risk_data["risk_score"] >= 20
