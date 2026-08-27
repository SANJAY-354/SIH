import urllib.request
import json

BASE = "http://127.0.0.1:8000/api/v1"

def post(url, data):
    req = urllib.request.Request(
        f"{BASE}{url}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]

def get(url):
    with urllib.request.urlopen(f"{BASE}{url}") as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]

# 1. Setup Business & Profile
biz = post("/businesses", {
    "name": "Apex Polymers Demo",
    "legal_name": "Apex Polymers Ltd",
    "contact_email": "compliance@apex.in"
})
prof = post("/business-profiles", {
    "business_id": biz["id"],
    "industry": "chemical",
    "location_state": "Tamil Nadu",
    "project_size": "large",
    "investment": 50000000,
    "business_activity": "Bulk organic chemicals",
    "hazardous_materials": True,
    "operational_stage": "pre-construction"
})

# 2. Identify Approvals & Generate Checklist
approvals = post("/approval-identification", {
    "business_id": biz["id"],
    "business_profile_id": prof["id"]
})
first_approval = approvals["approvals"][0]
print(f"Target Approval: {first_approval['approval_name']} ({first_approval['approval_id']})")

chk = post("/checklists/generate", {
    "business_id": biz["id"],
    "business_profile_id": prof["id"]
})
print(f"Checklist Generated: {chk['checklist_id']} with {chk['total_items']} items ({chk['mandatory_items']} mandatory)")

# 3. Create Application without checklist_id (verifying auto-link) & Submit
app = post("/applications", {
    "business_id": biz["id"],
    "approval_id": first_approval["approval_id"]
})
print(f"Application Created: {app['id']} (Auto-linked checklist_id: {app['checklist_id']})")

post(f"/applications/{app['id']}/submit", {})
print("Application Submitted.")

# 4. Call Risk Endpoints
risk = get(f"/applications/{app['id']}/risk")
exp = get(f"/applications/{app['id']}/risk/explanation")

print("\n=== LIVE API RISK RESPONSE ===")
print(json.dumps(risk, indent=2))

print("\n=== LIVE API RISK EXPLANATION (RAW FEATURE VECTOR) ===")
print(json.dumps(exp["raw_feature_vector"], indent=2))
