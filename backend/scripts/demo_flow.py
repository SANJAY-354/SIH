import asyncio
import json
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.core.database import Base, async_engine, AsyncSessionLocal
from app.domains.regulations.seed import seed_regulatory_prototype_data


async def run_demo():
    # 1. Initialize schema & seed
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_regulatory_prototype_data(session)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        print("=" * 80)
        print("STEP 1: Register Business")
        print("=" * 80)
        biz_payload = {
            "name": "Coromandel SynthChem Technologies Ltd",
            "legal_name": "Coromandel SynthChem Technologies Private Limited",
            "registration_number": "U24231TN2026PTC098765",
            "contact_email": "compliance@coromandel-synthchem.com",
            "contact_phone": "+91-44-28345678",
        }
        print("Request: POST /api/v1/businesses")
        print(json.dumps(biz_payload, indent=2))
        res_biz = await client.post("/api/v1/businesses", json=biz_payload)
        biz_data = res_biz.json()
        print("\nResponse Status:", res_biz.status_code)
        print(json.dumps(biz_data, indent=2))
        business_id = biz_data["data"]["id"]

        print("\n" + "=" * 80)
        print("STEP 2: Register Operational Business Profile")
        print("Profile: Chemical manufacturing + Tamil Nadu + Large + Hazardous materials")
        print("=" * 80)
        profile_payload = {
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "location_district": "Ranipet Industrial Estate",
            "project_size": "large",
            "investment": 150000000.0,
            "business_activity": "Manufacture of specialty synthetic resins, agrochemical intermediates, and industrial solvent processing",
            "hazardous_materials": True,
            "operational_stage": "pre-construction",
        }
        print("Request: POST /api/v1/business-profiles")
        print(json.dumps(profile_payload, indent=2))
        res_prof = await client.post("/api/v1/business-profiles", json=profile_payload)
        prof_data = res_prof.json()
        print("\nResponse Status:", res_prof.status_code)
        print(json.dumps(prof_data, indent=2))
        profile_id = prof_data["data"]["id"]

        print("\n" + "=" * 80)
        print("STEP 3: Deterministic Regulatory Approval Identification")
        print("=" * 80)
        ident_payload = {
            "business_id": business_id,
            "business_profile_id": profile_id,
        }
        print("Request: POST /api/v1/approval-identification")
        print(json.dumps(ident_payload, indent=2))
        res_ident = await client.post("/api/v1/approval-identification", json=ident_payload)
        ident_data = res_ident.json()
        print("\nResponse Status:", res_ident.status_code)
        print(json.dumps(ident_data, indent=2))

        print("\n" + "=" * 80)
        print("STEP 4: Retrieve Identified Approvals for Business")
        print("=" * 80)
        print(f"Request: GET /api/v1/approvals/{business_id}")
        res_get_appr = await client.get(f"/api/v1/approvals/{business_id}")
        print("\nResponse Status:", res_get_appr.status_code)
        print(json.dumps(res_get_appr.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 5: Generate Customised Compliance Checklist")
        print("=" * 80)
        chk_payload = {
            "business_id": business_id,
            "business_profile_id": profile_id,
        }
        print("Request: POST /api/v1/checklists/generate")
        print(json.dumps(chk_payload, indent=2))
        res_chk = await client.post("/api/v1/checklists/generate", json=chk_payload)
        chk_data = res_chk.json()
        print("\nResponse Status:", res_chk.status_code)
        print(json.dumps(chk_data, indent=2))

        print("\n" + "=" * 80)
        print("STEP 6: Retrieve Customised Checklist for Business")
        print("=" * 80)
        print(f"Request: GET /api/v1/checklists/{business_id}")
        res_get_chk = await client.get(f"/api/v1/checklists/{business_id}")
        print("\nResponse Status:", res_get_chk.status_code)
        print(json.dumps(res_get_chk.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 7: Verify Swagger OpenAPI Specification")
        print("=" * 80)
        res_openapi = await client.get("/api/v1/openapi.json")
        print("OpenAPI Schema Status:", res_openapi.status_code)
        schema = res_openapi.json()
        print("API Title:", schema.get("info", {}).get("title"))
        print("Total Endpoints:", len(schema.get("paths", {})))
        for path, methods in schema.get("paths", {}).items():
            print(f"  - {list(methods.keys())[0].upper()} {path}")


if __name__ == "__main__":
    asyncio.run(run_demo())
