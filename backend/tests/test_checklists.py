import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_checklist_generation_and_retrieval(async_client: AsyncClient):
    # 1. Register business & profile
    res_biz = await async_client.post(
        "/api/v1/businesses",
        json={"name": "Southern Polymers India Ltd", "contact_email": "ops@southernpolymers.com"},
    )
    assert res_biz.status_code == 201
    business_id = res_biz.json()["data"]["id"]

    res_prof = await async_client.post(
        "/api/v1/business-profiles",
        json={
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "investment": 80000000.0,
            "business_activity": "Polymer resin and synthetic adhesive manufacturing",
            "hazardous_materials": True,
            "operational_stage": "pre-construction",
        },
    )
    assert res_prof.status_code == 201
    profile_id = res_prof.json()["data"]["id"]

    # 2. Generate Checklist
    res_chk = await async_client.post(
        "/api/v1/checklists/generate",
        json={"business_id": business_id, "business_profile_id": profile_id},
    )
    assert res_chk.status_code == 201
    chk_data = res_chk.json()["data"]

    assert chk_data["business_id"] == business_id
    assert chk_data["total_items"] > 0
    assert chk_data["mandatory_items"] > 0
    assert len(chk_data["items"]) == chk_data["total_items"]

    # Verify each checklist item structure
    for item in chk_data["items"]:
        assert "item_id" in item
        assert "approval_id" in item
        assert "requirement_type" in item
        assert "requirement_name" in item
        assert isinstance(item["mandatory"], bool)
        assert item["status"] == "MISSING"
        assert "source_reference" in item
        assert item["source_reference"].startswith("DEMO-")

    # 3. Retrieve Checklist via GET /api/v1/checklists/{business_id}
    res_get = await async_client.get(f"/api/v1/checklists/{business_id}")
    assert res_get.status_code == 200
    get_data = res_get.json()["data"]

    assert get_data["checklist_id"] == chk_data["checklist_id"]
    assert get_data["total_items"] == chk_data["total_items"]
    assert len(get_data["items"]) == len(chk_data["items"])
