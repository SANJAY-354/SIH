import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_chemical_tamil_nadu_approval_identification(async_client: AsyncClient):
    # 1. Register business
    res_biz = await async_client.post(
        "/api/v1/businesses",
        json={"name": "Tamil Nadu Agro Chemicals Ltd", "contact_email": "env@tnagrochem.com"},
    )
    assert res_biz.status_code == 201
    business_id = res_biz.json()["data"]["id"]

    # 2. Register profile (Chemical + Tamil Nadu + Large + Hazardous Materials)
    res_prof = await async_client.post(
        "/api/v1/business-profiles",
        json={
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "investment": 120000000.0,
            "business_activity": "Agrochemical formulation and intermediate synthesis",
            "hazardous_materials": True,
            "operational_stage": "pre-construction",
        },
    )
    assert res_prof.status_code == 201
    profile_id = res_prof.json()["data"]["id"]

    # 3. Identify approvals
    res_ident = await async_client.post(
        "/api/v1/approval-identification",
        json={"business_id": business_id, "business_profile_id": profile_id},
    )
    assert res_ident.status_code == 200
    data = res_ident.json()["data"]

    assert data["business_id"] == business_id
    assert data["total_approvals"] >= 4

    approval_names = [a["approval_name"] for a in data["approvals"]]
    # Should include Environmental Clearance, TNPCB CTE, Hazardous Waste Auth, PESO, Fire NOC, Factory Plan
    assert any("Environmental Clearance" in n for n in approval_names)
    assert any("Consent to Establish" in n for n in approval_names)
    assert any("Hazardous Waste" in n for n in approval_names)
    assert any("Fire & Safety" in n for n in approval_names)

    # Verify field structure on each identified approval
    for item in data["approvals"]:
        assert "approval_id" in item
        assert "approval_name" in item
        assert "authority" in item
        assert "name" in item["authority"]
        assert "reason" in item
        assert isinstance(item["triggering_conditions"], list)
        assert len(item["triggering_conditions"]) > 0
        assert "required_documents" in item
        assert isinstance(item["required_documents"], list)
        assert "dependencies" in item
        assert isinstance(item["dependencies"], list)
        assert isinstance(item["inspection_required"], bool)
        assert isinstance(item["renewal_required"], bool)
        assert "source_reference" in item
        assert item["source_reference"].startswith("DEMO-")

    # 4. Test GET /api/v1/approvals/{business_id}
    res_get = await async_client.get(f"/api/v1/approvals/{business_id}")
    assert res_get.status_code == 200
    get_data = res_get.json()["data"]
    assert get_data["total_approvals"] == data["total_approvals"]
