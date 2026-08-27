import uuid
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_business_and_profile(async_client: AsyncClient):
    uid = uuid.uuid4().hex[:8]
    # 1. Create Business
    biz_payload = {
        "name": f"Apex Specialty Chemicals Pvt Ltd {uid}",
        "legal_name": f"Apex Specialty Chemicals Private Limited {uid}",
        "registration_number": f"U24110TN2026PTC{uid.upper()}",
        "contact_email": f"compliance_{uid}@apexchemicals.in",
        "contact_phone": "+91-9876543210",
    }
    res_biz = await async_client.post("/api/v1/businesses", json=biz_payload)
    assert res_biz.status_code == 201
    biz_data = res_biz.json()["data"]
    assert biz_data["name"] == biz_payload["name"]
    business_id = biz_data["id"]

    # 2. Create Business Profile
    profile_payload = {
        "business_id": business_id,
        "industry": "chemical",
        "location_state": "Tamil Nadu",
        "location_district": "Ranipet",
        "project_size": "large",
        "investment": 75000000.0,
        "business_activity": "Bulk active pharmaceutical ingredients & specialty organic synthesis",
        "hazardous_materials": True,
        "operational_stage": "pre-construction",
    }
    res_prof = await async_client.post("/api/v1/business-profiles", json=profile_payload)
    assert res_prof.status_code == 201
    prof_data = res_prof.json()["data"]
    assert prof_data["business_id"] == business_id
    assert prof_data["industry"] == "chemical"
    assert prof_data["hazardous_materials"] is True
