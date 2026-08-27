import asyncio
import json
import uuid
from httpx import ASGITransport, AsyncClient
from app.core.database import AsyncSessionLocal, Base, async_engine
from app.domains.regulations.seed import seed_regulatory_prototype_data
from app.main import app


async def run_risk_demo():
    # 1. Initialize schema & seed regulatory data
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_regulatory_prototype_data(session)

    uid = uuid.uuid4().hex[:6].upper()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        print("=" * 80)
        print("STEP 1: Register Enterprise, Profile & Identified Approvals")
        print("=" * 80)
        biz_payload = {
            "name": f"Coromandel Specialty Chem Ltd {uid}",
            "legal_name": f"Coromandel Specialty Chem Private Limited {uid}",
            "registration_number": f"U24299TN2026PTC{uid}",
            "contact_email": f"risk_{uid.lower()}@coromandel-chem.in",
        }
        res_biz = await client.post("/api/v1/businesses", json=biz_payload)
        business_id = res_biz.json()["data"]["id"]

        prof_payload = {
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "business_activity": "Active pharmaceutical intermediate synthesis",
            "hazardous_materials": True,
        }
        res_prof = await client.post("/api/v1/business-profiles", json=prof_payload)
        profile_id = res_prof.json()["data"]["id"]

        res_ident = await client.post(
            "/api/v1/approval-identification",
            json={"business_id": business_id, "business_profile_id": profile_id},
        )
        approvals = res_ident.json()["data"]["approvals"]
        target_appr = approvals[0]
        approval_id = target_appr["approval_id"]
        print(f"Business ID: {business_id}")
        print(f"Approval: {target_appr['approval_name']}")

        # 2. Generate Customised Checklist
        res_chk = await client.post(
            "/api/v1/checklists/generate",
            json={"business_id": business_id, "business_profile_id": profile_id},
        )
        checklist_data = res_chk.json()["data"]
        checklist_id = checklist_data["checklist_id"]
        total_chk_items = len(checklist_data["items"])
        print(f"Generated Checklist ID: {checklist_id} ({total_chk_items} items)")

        # 3. Create Application (auto-linked with checklist) & Submit
        res_app = await client.post(
            "/api/v1/applications",
            json={
                "business_id": business_id,
                "approval_id": approval_id,
                "business_profile_id": profile_id,
                "checklist_id": checklist_id,
            },
        )
        application_id = res_app.json()["data"]["id"]
        await client.post(f"/api/v1/applications/{application_id}/submit")

        print("\n" + "=" * 80)
        print("DEMO SCENARIO 1: Fresh Clean Submission -> Evaluated as LOW Risk")
        print("=" * 80)
        res_r1 = await client.get(f"/api/v1/applications/{application_id}/risk")
        print(json.dumps(res_r1.json(), indent=2))

        print("\n" + "=" * 80)
        print("DEMO SCENARIO 2: Unresolved Department Query -> Evaluated as MEDIUM Risk (+20 pts)")
        print("=" * 80)
        await client.post(
            f"/api/v1/applications/{application_id}/advance",
            json={"action": "START_DOCUMENT_REVIEW"},
        )
        await client.post(
            f"/api/v1/applications/{application_id}/query",
            json={
                "query_text": "Please provide fugitive VOC emission monitoring report.",
                "raised_by": "Senior Environmental Engineer",
            },
        )
        res_r2 = await client.get(f"/api/v1/applications/{application_id}/risk")
        print(json.dumps(res_r2.json(), indent=2))

        print("\n" + "=" * 80)
        print("DEMO SCENARIO 3: Compounding Bottlenecks at SLA Day 26 -> Evaluated as HIGH Risk (+45 pts)")
        print("=" * 80)
        # Advance to inspection pending while query remains unresolved or inspection scheduled
        await client.post(
            f"/api/v1/applications/{application_id}/query/respond",
            json={"response_text": "Uploaded VOC baseline data."},
        )
        await client.post(
            f"/api/v1/applications/{application_id}/advance",
            json={"action": "FORWARD_TO_DEPARTMENT"},
        )
        await client.post(
            f"/api/v1/applications/{application_id}/advance",
            json={"action": "SCHEDULE_INSPECTION"},
        )
        # Simulate Day 26 of 30 (SLA >= 75% consumed: +20, Inspection pending: +25 = 45+ score)
        res_r3 = await client.get(
            f"/api/v1/applications/{application_id}/risk?simulated_elapsed_days=26"
        )
        print(json.dumps(res_r3.json(), indent=2))

        print("\n" + "=" * 80)
        print("DEMO SCENARIO 4: Detailed Risk Explanation & Raw Feature Vector")
        print("=" * 80)
        res_exp = await client.get(
            f"/api/v1/applications/{application_id}/risk/explanation?simulated_elapsed_days=26"
        )
        print(json.dumps(res_exp.json(), indent=2))


if __name__ == "__main__":
    asyncio.run(run_risk_demo())
