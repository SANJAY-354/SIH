import io
import uuid
import fitz
import pytest
from httpx import AsyncClient


def create_sample_pdf_bytes(org_name: str, doc_type: str, cert_no: str, authority: str) -> bytes:
    """Helper to generate a valid PDF byte stream with structured compliance text."""
    doc = fitz.open()
    page = doc.new_page()
    content = (
        f"GOVERNMENT STATUTORY COMPLIANCE CLEARANCE REPORT\n"
        f"Document Type: {doc_type}\n"
        f"Issuing Authority: {authority}\n"
        f"Certificate No: {cert_no}\n"
        f"Date of Issue: 2026-05-15\n"
        f"Valid Till: 2030-05-14\n\n"
        f"This is to certify that M/s. {org_name} has satisfied all mandatory statutory requirements\n"
        f"and baseline impact standards under the Environment Protection & Air/Water Pollution Acts.\n\n"
        f"Project Activity: Synthetic chemical intermediate processing and formulation unit.\n"
        f"Location: SIPCOT Industrial Complex, Ranipet, Tamil Nadu.\n"
        f"Status: COMPLIANT & APPROVED\n"
    )
    page.insert_text((50, 60), content, fontsize=11)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@pytest.mark.asyncio
async def test_full_idp_upload_analyze_validate_flow(async_client: AsyncClient):
    uid = uuid.uuid4().hex[:8]
    biz_name = f"Coromandel Fine Chem Ltd {uid}"

    # 1. Register business
    res_biz = await async_client.post(
        "/api/v1/businesses",
        json={
            "name": biz_name,
            "legal_name": f"{biz_name} Private Limited",
            "registration_number": f"U24299TN2026PTC{uid.upper()}",
            "contact_email": f"env_{uid}@coromandelchem.in",
        },
    )
    assert res_biz.status_code == 201
    business_id = res_biz.json()["data"]["id"]

    # 2. Register profile
    res_prof = await async_client.post(
        "/api/v1/business-profiles",
        json={
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "investment": 90000000.0,
            "business_activity": "Active pharmaceutical intermediate synthesis",
            "hazardous_materials": True,
            "operational_stage": "pre-construction",
        },
    )
    assert res_prof.status_code == 201
    profile_id = res_prof.json()["data"]["id"]

    # 3. Generate Checklist
    res_chk = await async_client.post(
        "/api/v1/checklists/generate",
        json={"business_id": business_id, "business_profile_id": profile_id},
    )
    assert res_chk.status_code == 201
    checklist_data = res_chk.json()["data"]

    # Select the EIA report checklist item
    eia_items = [
        item for item in checklist_data["items"]
        if "Environment Impact Assessment" in item["requirement_name"]
    ]
    assert len(eia_items) > 0
    target_item = eia_items[0]
    target_item_id = target_item["item_id"]
    assert target_item["status"] == "MISSING"

    # 4. Generate demo EIA PDF matching business
    pdf_bytes = create_sample_pdf_bytes(
        org_name=biz_name,
        doc_type="Comprehensive Environment Impact Assessment (EIA) Report",
        cert_no=f"EC-TN-{uid.upper()}-2026",
        authority="Ministry of Environment, Forest and Climate Change (MoEFCC)",
    )

    # 5. POST /api/v1/documents/upload
    files = {"file": ("eia_report_final.pdf", pdf_bytes, "application/pdf")}
    data = {"business_id": business_id, "checklist_item_id": target_item_id}
    res_upload = await async_client.post("/api/v1/documents/upload", data=data, files=files)
    assert res_upload.status_code == 201
    upload_res = res_upload.json()["data"]
    document_id = upload_res["document_id"]
    assert upload_res["status"] == "UPLOADED"

    # Verify checklist item updated to UPLOADED
    res_chk_after_upload = await async_client.get(f"/api/v1/checklists/{business_id}")
    updated_items = {i["item_id"]: i for i in res_chk_after_upload.json()["data"]["items"]}
    assert updated_items[target_item_id]["status"] == "UPLOADED"

    # 6. POST /api/v1/documents/{document_id}/analyze
    res_analyze = await async_client.post(f"/api/v1/documents/{document_id}/analyze")
    assert res_analyze.status_code == 200
    analysis_res = res_analyze.json()["data"]
    assert analysis_res["status"] == "ANALYZED"
    metadata = analysis_res["metadata"]
    assert "Environment Impact Assessment" in metadata["document_type"]
    assert biz_name.lower() in metadata["organization_name"].lower()
    assert metadata["document_number"] == f"EC-TN-{uid.upper()}-2026"
    assert "MoEFCC" in metadata["issuing_authority"]
    assert metadata["expiry_date"] == "2030-05-14"

    # 7. POST /api/v1/documents/{document_id}/validate
    res_val = await async_client.post(f"/api/v1/documents/{document_id}/validate")
    assert res_val.status_code == 200
    val_res = res_val.json()["data"]
    assert val_res["validation_status"] == "VALID"
    assert val_res["score"] >= 0.8
    assert len(val_res["checks"]) == 5
    assert all(c["passed"] for c in val_res["checks"])
    assert val_res["checklist_item_status"] == "VALID"

    # 8. Verify checklist item updated to VALID in DB
    res_chk_final = await async_client.get(f"/api/v1/checklists/{business_id}")
    final_items = {i["item_id"]: i for i in res_chk_final.json()["data"]["items"]}
    assert final_items[target_item_id]["status"] == "VALID"

    # 9. GET /api/v1/documents/{document_id}/validation
    res_get_val = await async_client.get(f"/api/v1/documents/{document_id}/validation")
    assert res_get_val.status_code == 200
    assert res_get_val.json()["data"]["validation_status"] == "VALID"

    # 10. GET /api/v1/documents/{business_id}
    res_get_docs = await async_client.get(f"/api/v1/documents/{business_id}")
    assert res_get_docs.status_code == 200
    docs_list = res_get_docs.json()["data"]
    assert len(docs_list) >= 1
    assert docs_list[0]["document_id"] == document_id
    assert docs_list[0]["latest_validation"]["validation_status"] == "VALID"


@pytest.mark.asyncio
async def test_idp_validation_mismatch_fails_cleanly(async_client: AsyncClient):
    uid = uuid.uuid4().hex[:8]
    biz_name = f"Valid Registered Enterprise {uid}"

    # 1. Register business
    res_biz = await async_client.post(
        "/api/v1/businesses",
        json={"name": biz_name, "contact_email": f"test_{uid}@biz.com"},
    )
    assert res_biz.status_code == 201
    business_id = res_biz.json()["data"]["id"]

    # 2. Register profile
    res_prof = await async_client.post(
        "/api/v1/business-profiles",
        json={
            "business_id": business_id,
            "industry": "chemical",
            "location_state": "Tamil Nadu",
            "project_size": "large",
            "business_activity": "Solvent purification",
            "hazardous_materials": True,
        },
    )
    assert res_prof.status_code == 201
    profile_id = res_prof.json()["data"]["id"]

    # 3. Generate Checklist
    res_chk = await async_client.post(
        "/api/v1/checklists/generate",
        json={"business_id": business_id, "business_profile_id": profile_id},
    )
    checklist_data = res_chk.json()["data"]
    target_item = checklist_data["items"][0]
    target_item_id = target_item["item_id"]

    # 4. Create PDF with a COMPLETELY DIFFERENT COMPANY NAME (Fraud/Mismatch test)
    wrong_pdf_bytes = create_sample_pdf_bytes(
        org_name="Totally Unrelated Competitor Corp Ltd",
        doc_type=target_item["requirement_name"],
        cert_no="FAKE-CERT-9999",
        authority="Tamil Nadu Pollution Control Board (TNPCB)",
    )

    # 5. Upload & Validate
    files = {"file": ("wrong_doc.pdf", wrong_pdf_bytes, "application/pdf")}
    res_up = await async_client.post(
        "/api/v1/documents/upload",
        data={"business_id": business_id, "checklist_item_id": target_item_id},
        files=files,
    )
    doc_id = res_up.json()["data"]["document_id"]

    res_val = await async_client.post(f"/api/v1/documents/{doc_id}/validate")
    assert res_val.status_code == 200
    val_data = res_val.json()["data"]

    # Should be INVALID due to organization mismatch
    assert val_data["validation_status"] == "INVALID"
    assert any("Organization mismatch" in r for r in val_data["failure_reasons"])
    assert val_data["checklist_item_status"] == "INVALID"

    # Verify checklist item status is INVALID
    res_chk_verify = await async_client.get(f"/api/v1/checklists/{business_id}")
    items_map = {i["item_id"]: i for i in res_chk_verify.json()["data"]["items"]}
    assert items_map[target_item_id]["status"] == "INVALID"
