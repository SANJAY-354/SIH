import asyncio
import json
import fitz
from httpx import ASGITransport, AsyncClient
from app.core.database import AsyncSessionLocal, Base, async_engine
from app.domains.regulations.seed import seed_regulatory_prototype_data
from app.main import app


def generate_eia_pdf(biz_name: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    content = (
        "MINISTRY OF ENVIRONMENT, FOREST AND CLIMATE CHANGE (MoEFCC)\n"
        "GOVERNMENT OF INDIA - IMPACT ASSESSMENT DIVISION\n\n"
        "STATUTORY CLEARANCE & BASELINE IMPACT EVALUATION REPORT\n"
        "Document Type: Comprehensive Environment Impact Assessment (EIA) Report\n"
        "Issuing Authority: Ministry of Environment, Forest and Climate Change (MoEFCC)\n"
        "Certificate No: EC-MOEFCC-TN-2026-8891\n"
        "Date of Issue: 2026-06-10\n"
        "Valid Till: 2033-06-09\n\n"
        f"This is to certify that M/s. {biz_name} has submitted the comprehensive\n"
        "Environment Impact Assessment (EIA) study and Risk Assessment for its proposed\n"
        "synthetic chemical intermediate and bulk resin formulation facility.\n"
        "Location: SIPCOT Industrial Complex, Phase II, Ranipet District, Tamil Nadu.\n\n"
        "Statutory Status: APPROVED & COMPLIANT\n"
    )
    page.insert_text((40, 50), content, fontsize=11)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


async def run_idp_demo():
    # 1. Initialize schema & seed
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_regulatory_prototype_data(session)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        print("=" * 80)
        print("IDP DEMO STEP 1: Register Business & Operational Profile")
        print("=" * 80)
        biz_payload = {
            "name": "Coromandel SynthChem Technologies Ltd",
            "legal_name": "Coromandel SynthChem Technologies Private Limited",
            "registration_number": "U24231TN2026PTC778899",
            "contact_email": "compliance@coromandel-synthchem.com",
            "contact_phone": "+91-44-28345678",
        }
        res_biz = await client.post("/api/v1/businesses", json=biz_payload)
        business_id = res_biz.json()["data"]["id"]

        prof_payload = {
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "location_district": "Ranipet",
            "project_size": "large",
            "investment": 150000000.0,
            "business_activity": "Specialty synthetic resin formulation",
            "hazardous_materials": True,
            "operational_stage": "pre-construction",
        }
        res_prof = await client.post("/api/v1/business-profiles", json=prof_payload)
        profile_id = res_prof.json()["data"]["id"]

        print("Business ID:", business_id)
        print("Profile ID:", profile_id)

        print("\n" + "=" * 80)
        print("IDP DEMO STEP 2: Generate Customised Checklist")
        print("=" * 80)
        res_chk = await client.post(
            "/api/v1/checklists/generate",
            json={"business_id": business_id, "business_profile_id": profile_id},
        )
        chk_data = res_chk.json()["data"]
        print(f"Checklist ID: {chk_data['checklist_id']} (Total Items: {chk_data['total_items']})")

        # Find EIA report checklist item
        eia_item = next(
            i for i in chk_data["items"]
            if "Environment Impact Assessment" in i["requirement_name"]
        )
        eia_item_id = eia_item["item_id"]
        print(f"Target Requirement: '{eia_item['requirement_name']}'")
        print(f"Initial Status: '{eia_item['status']}'")

        print("\n" + "=" * 80)
        print("IDP DEMO STEP 3: Upload EIA PDF Document (POST /api/v1/documents/upload)")
        print("=" * 80)
        pdf_bytes = generate_eia_pdf("Coromandel SynthChem Technologies Ltd")
        files = {"file": ("eia_clearance_report_2026.pdf", pdf_bytes, "application/pdf")}
        data = {"business_id": business_id, "checklist_item_id": eia_item_id}
        res_upload = await client.post("/api/v1/documents/upload", data=data, files=files)
        print("Response Status:", res_upload.status_code)
        upload_resp = res_upload.json()
        print(json.dumps(upload_resp, indent=2))
        document_id = upload_resp["data"]["document_id"]

        print("\n" + "=" * 80)
        print(f"IDP DEMO STEP 4: Analyze Document (POST /api/v1/documents/{document_id}/analyze)")
        print("=" * 80)
        res_analyze = await client.post(f"/api/v1/documents/{document_id}/analyze")
        print("Response Status:", res_analyze.status_code)
        analyze_resp = res_analyze.json()
        print(json.dumps(analyze_resp, indent=2))

        print("\n" + "=" * 80)
        print(f"IDP DEMO STEP 5: Validate Document (POST /api/v1/documents/{document_id}/validate)")
        print("=" * 80)
        res_val = await client.post(f"/api/v1/documents/{document_id}/validate")
        print("Response Status:", res_val.status_code)
        val_resp = res_val.json()
        print(json.dumps(val_resp, indent=2))

        print("\n" + "=" * 80)
        print(f"IDP DEMO STEP 6: Verify Updated Checklist (GET /api/v1/checklists/{business_id})")
        print("=" * 80)
        res_chk_updated = await client.get(f"/api/v1/checklists/{business_id}")
        chk_updated = res_chk_updated.json()["data"]
        updated_eia_item = next(i for i in chk_updated["items"] if i["item_id"] == eia_item_id)
        print(f"Requirement: {updated_eia_item['requirement_name']}")
        print(f"Updated Status: {updated_eia_item['status']}")
        print(f"Comments: {updated_eia_item['comments']}")

        print("\n" + "=" * 80)
        print(f"IDP DEMO STEP 7: Retrieve Validation Report (GET /api/v1/documents/{document_id}/validation)")
        print("=" * 80)
        res_val_report = await client.get(f"/api/v1/documents/{document_id}/validation")
        print(json.dumps(res_val_report.json(), indent=2))


if __name__ == "__main__":
    asyncio.run(run_idp_demo())
