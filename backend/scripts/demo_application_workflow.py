import asyncio
import json
import uuid
from httpx import ASGITransport, AsyncClient
from app.core.database import AsyncSessionLocal, Base, async_engine
from app.domains.regulations.seed import seed_regulatory_prototype_data
from app.main import app


async def run_workflow_demo():
    # 1. Initialize schema & seed regulatory data
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_regulatory_prototype_data(session)

    uid = uuid.uuid4().hex[:6].upper()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        print("=" * 80)
        print("STEP 1: Register Chemical Manufacturing Business & Profile")
        print("=" * 80)
        biz_payload = {
            "name": f"Coromandel Advanced Organics Ltd {uid}",
            "legal_name": f"Coromandel Advanced Organics Private Limited {uid}",
            "registration_number": f"U24299TN2026PTC{uid}",
            "contact_email": f"regulatory_{uid.lower()}@coromandel-organics.in",
            "contact_phone": "+91-44-24567890",
        }
        res_biz = await client.post("/api/v1/businesses", json=biz_payload)
        business_id = res_biz.json()["data"]["id"]

        prof_payload = {
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "location_district": "Ranipet",
            "project_size": "large",
            "investment": 120000000.0,
            "business_activity": "Active pharmaceutical intermediate synthesis",
            "hazardous_materials": True,
            "operational_stage": "pre-construction",
        }
        res_prof = await client.post("/api/v1/business-profiles", json=prof_payload)
        profile_id = res_prof.json()["data"]["id"]

        print(f"Registered Business ID: {business_id}")
        print(f"Registered Profile ID: {profile_id}")

        # 2. Identify Approvals
        res_approvals = await client.post(
            "/api/v1/approval-identification",
            json={"business_id": business_id, "business_profile_id": profile_id},
        )
        approvals = res_approvals.json()["data"]["approvals"]
        env_approval = next(a for a in approvals if "Environmental Clearance" in a["approval_name"])
        approval_id = env_approval["approval_id"]
        print(f"Selected Approval: '{env_approval['approval_name']}' (ID: {approval_id})")

        print("\n" + "=" * 80)
        print("STEP 2: Create Application (POST /api/v1/applications) -> State: DRAFT")
        print("=" * 80)
        res_create = await client.post(
            "/api/v1/applications",
            json={
                "business_id": business_id,
                "business_profile_id": profile_id,
                "approval_id": approval_id,
                "applicant_notes": "Application for Category A synthetic intermediate unit.",
            },
        )
        app_data = res_create.json()["data"]
        application_id = app_data["id"]
        print(json.dumps(res_create.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 3: Submit Application (POST /api/v1/applications/{id}/submit) -> State: SUBMITTED")
        print("=" * 80)
        res_submit = await client.post(f"/api/v1/applications/{application_id}/submit")
        print(json.dumps(res_submit.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 4: Advance Stage 1: START_DOCUMENT_REVIEW -> State: DOCUMENT_REVIEW")
        print("=" * 80)
        res_stage1 = await client.post(
            f"/api/v1/applications/{application_id}/advance",
            json={
                "action": "START_DOCUMENT_REVIEW",
                "actor": "document_scrutiny_cell",
                "comments": "EIA and risk assessment reports assigned for scrutiny.",
            },
        )
        print(json.dumps(res_stage1.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 5: Advance Stage 2: FORWARD_TO_DEPARTMENT -> State: DEPARTMENT_REVIEW")
        print("=" * 80)
        res_stage2 = await client.post(
            f"/api/v1/applications/{application_id}/advance",
            json={
                "action": "FORWARD_TO_DEPARTMENT",
                "actor": "scrutiny_officer",
                "department_id": "DEPT_MOEFCC_IA",
                "assigned_user": "Senior Environmental Scientist",
                "comments": "Document verification completed. Forwarded to MoEFCC Expert Appraisal Committee.",
            },
        )
        print(json.dumps(res_stage2.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 6: Query Cycle: Raise Query (POST /query) -> State: QUERY_RAISED")
        print("=" * 80)
        res_query = await client.post(
            f"/api/v1/applications/{application_id}/query",
            json={
                "query_text": "Please furnish ground water clearance certificate and zero liquid discharge (ZLD) scheme.",
                "raised_by": "EAC Desk Officer",
            },
        )
        print(json.dumps(res_query.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 7: Query Cycle: Respond to Query (POST /query/respond) -> State: QUERY_RESPONDED")
        print("=" * 80)
        res_respond = await client.post(
            f"/api/v1/applications/{application_id}/query/respond",
            json={
                "response_text": "Uploaded ZLD schematic drawing and CGWA NOC reference.",
                "responded_by": "Applicant Environmental Consultant",
            },
        )
        print(json.dumps(res_respond.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 8: Advance Stage 3: SCHEDULE_INSPECTION -> State: INSPECTION_PENDING")
        print("=" * 80)
        # Advance back to department review then inspection
        await client.post(
            f"/api/v1/applications/{application_id}/advance",
            json={"action": "FORWARD_TO_DEPARTMENT", "actor": "eac_desk", "comments": "Clarifications accepted."},
        )
        res_stage3 = await client.post(
            f"/api/v1/applications/{application_id}/advance",
            json={
                "action": "SCHEDULE_INSPECTION",
                "actor": "regional_officer",
                "comments": "Site verification scheduled for Ranipet manufacturing location.",
            },
        )
        print(json.dumps(res_stage3.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 9: Retrieve Application Timeline (GET /api/v1/applications/{id}/timeline)")
        print("=" * 80)
        res_tl = await client.get(f"/api/v1/applications/{application_id}/timeline")
        print(json.dumps(res_tl.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 10: Retrieve Real-Time Production SLA Calculation (GET /api/v1/applications/{id}/sla)")
        print("=" * 80)
        res_sla = await client.get(f"/api/v1/applications/{application_id}/sla")
        print(json.dumps(res_sla.json(), indent=2))

        print("\n" + "=" * 80)
        print("STEP 11: DEMO Prototype SLA Lifecycle Simulation (Days 0, 20, 26, 31)")
        print("=" * 80)
        for sim_day in (0, 20, 26, 31):
            res_sim = await client.post(
                f"/api/v1/applications/{application_id}/sla/simulate",
                json={"elapsed_days": float(sim_day)},
            )
            sim_data = res_sim.json()["data"]
            print(
                f"-> Simulation Day {sim_day:2d} of {sim_data['sla_days']}d SLA | "
                f"Elapsed: {sim_data['elapsed_days']:4.1f}d ({sim_data['elapsed_pct']*100:5.1f}%) | "
                f"Remaining: {sim_data['remaining_days']:4.1f}d | "
                f"Status: {sim_data['sla_status']:11s} | "
                f"Breached: {str(sim_data['is_breached']):5s}"
            )


if __name__ == "__main__":
    asyncio.run(run_workflow_demo())
