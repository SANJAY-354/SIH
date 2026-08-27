import io
import json
import urllib.request
import urllib.parse
import fitz

BASE = "http://127.0.0.1:8000/api/v1"

def api_post_json(url, data):
    req = urllib.request.Request(
        f"{BASE}{url}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]

def api_get_json(url, params=None):
    full_url = f"{BASE}{url}"
    if params:
        full_url += f"?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(full_url) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]

def api_post_multipart(url, fields, file_field, filename, file_bytes, mime_type):
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    body = bytearray()
    
    for k, v in fields.items():
        if v is not None:
            body.extend(f"--{boundary}\r\n".encode("utf-8"))
            body.extend(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode("utf-8"))
            body.extend(f"{v}\r\n".encode("utf-8"))
            
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'.encode("utf-8"))
    body.extend(f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8"))
    body.extend(file_bytes)
    body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))
    
    req = urllib.request.Request(
        f"{BASE}{url}",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]

def create_valid_pdf_bytes(org_name: str, doc_type: str, cert_no: str, authority: str) -> bytes:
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

print("=================================================================")
print("STARTING FULL END-TO-END VERIFICATION OF REGULIX PLATFORM")
print("=================================================================")

# 1. Create Business & Business Profile
print("\n[Step 1] Creating Business and Business Profile...")
biz = api_post_json("/businesses", {
    "name": "Coromandel Bulk Organics Ltd",
    "legal_name": "Coromandel Bulk Organics Private Limited",
    "contact_email": "compliance@coromandel-bulk.in",
    "contact_phone": "+91 98401 23456"
})
business_id = biz["id"]
biz_name = biz["name"]
print(f" -> Business created: {biz['name']} (ID: {business_id})")

prof = api_post_json("/business-profiles", {
    "business_id": business_id,
    "industry": "chemical",
    "location_state": "Tamil Nadu",
    "project_size": "large",
    "investment": 65000000,
    "business_activity": "Specialty polymer resins & hazardous chemical intermediate synthesis",
    "hazardous_materials": True,
    "operational_stage": "pre-construction"
})
profile_id = prof["id"]
print(f" -> Profile created: {prof['industry']} in {prof['location_state']} (ID: {profile_id})")

# 2. Identify Applicable Approvals
print("\n[Step 2] Identifying Applicable Statutory Approvals...")
approvals_res = api_post_json("/approval-identification", {
    "business_id": business_id,
    "business_profile_id": profile_id
})
approvals = approvals_res["approvals"]
print(f" -> Total identified approvals: {approvals_res['total_approvals']}")
assert len(approvals) > 0, "No approvals identified!"
target_approval = approvals[0]
approval_id = target_approval["approval_id"]
print(f" -> Target Approval for Application: {target_approval['approval_name']} ({target_approval['approval_id']})")
for appr in approvals:
    print(f"    * {appr['approval_name']} ({len(appr['required_documents'])} docs, {len(appr['dependencies'])} deps)")

# 3. Generate Customised Checklist
print("\n[Step 3] Generating Customised Compliance Checklist...")
chk_res = api_post_json("/checklists/generate", {
    "business_id": business_id,
    "business_profile_id": profile_id
})
checklist_id = chk_res["checklist_id"]
print(f" -> Customised Checklist created: {checklist_id}")
print(f" -> Total Checklist Items: {chk_res['total_items']} ({chk_res['mandatory_items']} mandatory)")
assert chk_res["total_items"] > 0, "Checklist has 0 items!"

# Find a checklist item corresponding to our target approval
target_items = [i for i in chk_res["items"] if i["approval_id"] == approval_id]
assert len(target_items) > 0, "No checklist items found for target approval!"
target_item = target_items[0]
checklist_item_id = target_item["item_id"]
print(f" -> Selected Item for Evidence Upload: '{target_item['requirement_name']}' (ID: {checklist_item_id})")

# 4. Upload a required document
print("\n[Step 4] Uploading Document Evidence...")
pdf_bytes = create_valid_pdf_bytes(
    org_name=biz_name,
    doc_type=target_item["requirement_name"],
    cert_no="EC-TN-2026-0892",
    authority=target_approval["authority"]["name"]
)

doc_upload = api_post_multipart(
    "/documents/upload",
    fields={"business_id": business_id, "checklist_item_id": checklist_item_id},
    file_field="file",
    filename="Environmental_Clearance_Report.pdf",
    file_bytes=pdf_bytes,
    mime_type="application/pdf"
)
document_id = doc_upload["document_id"]
print(f" -> Document Uploaded: {doc_upload['filename']} (ID: {document_id})")

# 5. Analyze the document (OCR & Metadata extraction)
print("\n[Step 5] Analyzing Document via IDP Engine...")
analysis_res = api_post_json(f"/documents/{document_id}/analyze", {})
print(f" -> Analysis Status: {analysis_res['status']}")
print(f" -> OCR Applied: {analysis_res['ocr_applied']}")
print(f" -> Extracted Metadata: {analysis_res['metadata']}")
assert analysis_res["metadata"] is not None, "Metadata extraction failed!"

# 6. Validate the document
print("\n[Step 6] Validating Document against Business Profile & Statutory Rules...")
val_res = api_post_json(f"/documents/{document_id}/validate", {})
print(f" -> Validation Status: {val_res['validation_status']}")
print(f" -> Validation Score: {val_res['score']}")
print(f" -> Checks Passed: {len([c for c in val_res['checks'] if c['passed']])} / {len(val_res['checks'])}")
for check in val_res["checks"]:
    print(f"    * [{ 'PASS' if check['passed'] else 'FAIL' }] {check['check_name']}: {check['reason']}")
assert val_res["validation_status"] == "VALID", f"Validation status should be VALID, got {val_res['validation_status']}"

# 7. Verify Checklist Item Status Updated
print("\n[Step 7] Verifying Customised Checklist Item Status Update...")
updated_chk = api_get_json(f"/checklists/{business_id}")
updated_target_item = next(i for i in updated_chk["items"] if i["item_id"] == checklist_item_id)
print(f" -> Checklist Item '{updated_target_item['requirement_name']}' Status is now: {updated_target_item['status']}")
assert updated_target_item["status"] == "VALID", "Checklist item status was not updated to VALID!"

# 8. Create Application
print("\n[Step 8] Creating Application with Checklist Context...")
app_res = api_post_json("/applications", {
    "business_id": business_id,
    "approval_id": approval_id,
    "checklist_id": checklist_id,
    "applicant_notes": "Application for statutory environmental clearance and CTE consent."
})
application_id = app_res["id"]
app_number = app_res["application_number"]
print(f" -> Application Created: {app_number} (ID: {application_id})")
print(f" -> Initial Status: {app_res['status']}")
assert app_res["status"] == "DRAFT", "Initial status should be DRAFT"
assert app_res["checklist_id"] == checklist_id, "Checklist was not linked to Application!"

# 9. Submit Application
print("\n[Step 9] Submitting Application (DRAFT -> SUBMITTED)...")
submit_res = api_post_json(f"/applications/{application_id}/submit", {})
print(f" -> Application Status: {submit_res['status']}")
assert submit_res["status"] == "SUBMITTED", "Status should be SUBMITTED after submission"

# 10. Advance through Department Review
print("\n[Step 10] Advancing through Department Review...")
adv1 = api_post_json(f"/applications/{application_id}/advance", {
    "action": "START_DOCUMENT_REVIEW",
    "actor": "scrutiny_officer",
    "comments": "Starting initial document review."
})
print(f" -> Advanced to: {adv1['status']}")
assert adv1["status"] == "DOCUMENT_REVIEW", "Status should be DOCUMENT_REVIEW"

adv2 = api_post_json(f"/applications/{application_id}/advance", {
    "action": "FORWARD_TO_DEPARTMENT",
    "actor": "scrutiny_officer",
    "comments": "Forwarding to environmental engineering division for technical scrutiny."
})
print(f" -> Advanced to: {adv2['status']}")
assert adv2["status"] == "DEPARTMENT_REVIEW", "Status should be DEPARTMENT_REVIEW"

# 11. Raise a Query
print("\n[Step 11] Raising Clarification Query from Department...")
query_res = api_post_json(f"/applications/{application_id}/query", {
    "query_text": "Please provide clarified water balance and effluent treatment plant layout diagram.",
    "raised_by": "env_officer_tnpcb"
})
print(f" -> Application Status: {query_res['status']}")
assert query_res["status"] == "QUERY_RAISED", "Status should be QUERY_RAISED"

# 12. Respond to the Query
print("\n[Step 12] Responding to Clarification Query...")
resp_res = api_post_json(f"/applications/{application_id}/query/respond", {
    "response_text": "Clarified water balance diagram and ETP zero-liquid-discharge layout submitted as Annexure B.",
    "responded_by": "applicant_officer"
})
print(f" -> Application Status: {resp_res['status']}")
assert resp_res["status"] == "QUERY_RESPONDED", "Status should be QUERY_RESPONDED"

# 13. Move to Inspection Pending
print("\n[Step 13] Moving Application to Inspection Pending...")
adv_dept = api_post_json(f"/applications/{application_id}/advance", {
    "action": "FORWARD_TO_DEPARTMENT",
    "actor": "scrutiny_officer",
    "comments": "Query response reviewed and accepted. Resuming technical review."
})
print(f" -> Advanced to: {adv_dept['status']}")
assert adv_dept["status"] == "DEPARTMENT_REVIEW"

adv_insp = api_post_json(f"/applications/{application_id}/advance", {
    "action": "SCHEDULE_INSPECTION",
    "actor": "superintending_officer",
    "comments": "Physical site verification scheduled by joint inspection team."
})
print(f" -> Application Status: {adv_insp['status']}")
assert adv_insp["status"] == "INSPECTION_PENDING", "Status should be INSPECTION_PENDING"

# 14. Retrieve Application Timeline
print("\n[Step 14] Retrieving Chronological Application Timeline...")
timeline = api_get_json(f"/applications/{application_id}/timeline")
print(f" -> Total Timeline Events: {timeline['total_events']}")
assert timeline["total_events"] >= 6, "Expected at least 6 chronological workflow events!"
for idx, evt in enumerate(timeline["events"], 1):
    print(f"    {idx}. [{evt['event_type']}] {evt['title']} ({evt['actor']})")

# 15. Retrieve SLA
print("\n[Step 15] Retrieving Real-time SLA Monitoring...")
sla = api_get_json(f"/applications/{application_id}/sla")
print(f" -> SLA Days: {sla['sla_days']}")
print(f" -> Elapsed Days: {sla['elapsed_days']}")
print(f" -> Remaining Days: {sla['remaining_days']}")
print(f" -> SLA Status: {sla['sla_status']}")
assert sla["sla_status"] in ("ON_TIME", "APPROACHING", "BREACHED")

# 16. Run SLA Simulation at Days 0, 20, 26, 31
print("\n[Step 16] Running Prototype SLA Simulations...")
sim_days = [0, 20, 26, 31]
expected_sla = {0: "ON_TIME", 20: "ON_TIME", 26: "APPROACHING", 31: "BREACHED"}
for d in sim_days:
    sim_res = api_post_json(f"/applications/{application_id}/sla/simulate", {"elapsed_days": d})
    print(f" -> Simulated Day {d}: Status = {sim_res['sla_status']} (Elapsed: {sim_res['elapsed_pct']*100:.1f}%, Remaining: {sim_res['remaining_days']:.1f}d) - Expected: {expected_sla[d]}")
    assert sim_res["sla_status"] == expected_sla[d], f"Day {d} simulation failed! Got {sim_res['sla_status']}, expected {expected_sla[d]}"

# 17. Retrieve Risk Assessment
print("\n[Step 17] Retrieving Delay-Risk Assessment...")
risk = api_get_json(f"/applications/{application_id}/risk")
print(f" -> Risk Score: {risk['risk_score']} / 100")
print(f" -> Risk Level: {risk['risk_level']}")
print(f" -> Prototype Disclaimer: {risk['disclaimer']}")
print(" -> Contributing Factors:")
for f in risk["contributing_factors"]:
    print(f"    * [{f['factor']} (+{f['impact']} pts)]: {f['explanation']} (Source: {f['source_data']})")
print(" -> Recommended Actions:")
for a in risk["recommended_actions"]:
    print(f"    * {a}")

# 18. Retrieve Detailed Risk Explanation & Feature Vector
print("\n[Step 18] Retrieving Detailed Risk Explanation & Feature Vector...")
exp = api_get_json(f"/applications/{application_id}/risk/explanation")
rfv = exp["raw_feature_vector"]
print(" -> Raw Feature Vector:")
for k, v in rfv.items():
    print(f"    {k}: {v}")

print("\n--- ASSERTIONS ON RISK FEATURE VECTOR ---")
print(f"total_checklist_items: {rfv['total_checklist_items']} (Assert == 3)")
assert rfv["total_checklist_items"] == 3, f"Expected 3 target approval checklist items, got {rfv['total_checklist_items']}"
print(f"valid_documents: {rfv['valid_documents']} (Assert == 1)")
assert rfv["valid_documents"] == 1, f"Expected 1 valid doc, got {rfv['valid_documents']}"
print(f"missing_mandatory_docs: {rfv['missing_mandatory_docs']} (Assert == 2)")
assert rfv["missing_mandatory_docs"] == 2, f"Expected 2 missing mandatory docs, got {rfv['missing_mandatory_docs']}"
print(f"invalid_docs: {rfv['invalid_docs']} (Assert == 0)")
assert rfv["invalid_docs"] == 0
print(f"document_completeness_pct: {rfv['document_completeness_pct']} (Assert == 0.3333)")
assert rfv["document_completeness_pct"] == round(1/3, 4)
print(f"is_inspection_pending: {rfv['is_inspection_pending']} (Assert True)")
assert rfv["is_inspection_pending"] is True, "is_inspection_pending should be True"
assert risk["risk_score"] == 45, f"Expected 45 risk score (20 missing docs + 25 inspection pending), got {risk['risk_score']}"
assert risk["risk_level"] == "MEDIUM", f"Expected MEDIUM risk level, got {risk['risk_level']}"

print("\n=================================================================")
print("ALL 18 END-TO-END VERIFICATION STEPS PASSED PERFECTLY!")
print("=================================================================")
