const API_BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1";

// ─── Business & Profile ───────────────────────────────────────────────────────

export interface BusinessRegistrationPayload {
  name: string;
  legal_name?: string;
  contact_email: string;
  contact_phone?: string;
}

export interface BusinessProfilePayload {
  business_id: string;
  industry: string;
  location_state: string;
  project_size: string;
  investment: number;
  business_activity: string;
  hazardous_materials: boolean;
  operational_stage: string;
}

// ─── Approvals ────────────────────────────────────────────────────────────────

export interface AuthorityInfo {
  id?: string;
  code?: string;
  name: string;
  jurisdiction_level?: string;
  state?: string;
  website_url?: string;
}

export interface ApprovalRequirementItem {
  id?: string;
  requirement_type: string;
  name: string;
  description?: string;
  mandatory: boolean;
  source_reference: string;
}

export interface IdentifiedApprovalItem {
  approval_id: string;
  approval_name: string;
  approval_code?: string;
  authority: AuthorityInfo;
  reason: string;
  triggering_conditions: string[];
  required_documents: ApprovalRequirementItem[];
  dependencies: string[];
  inspection_required: boolean;
  renewal_required: boolean;
  source_reference: string;
}

export interface ApprovalIdentificationResult {
  business_id: string;
  business_profile_id: string;
  total_approvals: number;
  approvals: IdentifiedApprovalItem[];
}

// ─── Checklists ───────────────────────────────────────────────────────────────

export type ChecklistItemStatus =
  | "MISSING"
  | "UPLOADED"
  | "VALID"
  | "INVALID"
  | "NEEDS_REVIEW";

export interface ChecklistItemResponse {
  item_id: string;
  approval_id: string;
  approval_name?: string;
  requirement_type: string;
  requirement_name: string;
  description?: string;
  mandatory: boolean;
  status: ChecklistItemStatus;
  source_reference: string;
  comments?: string;
}

export interface ChecklistResponse {
  checklist_id: string;
  business_id: string;
  business_profile_id: string;
  title: string;
  status: string;
  total_items: number;
  mandatory_items: number;
  items: ChecklistItemResponse[];
  created_at: string;
  updated_at: string;
}

// ─── Documents ────────────────────────────────────────────────────────────────

export interface ExtractedMetadata {
  document_type?: string;
  organization_name?: string;
  document_number?: string;
  issuing_authority?: string;
  issue_date?: string;
  expiry_date?: string;
  raw_confidence?: number;
}

export interface ValidationCheckItem {
  check_name: string;
  passed: boolean;
  reason: string;
  severity?: string;
}

export interface DocumentUploadResponse {
  document_id: string;
  business_id: string;
  checklist_item_id?: string;
  filename: string;
  file_size: number;
  mime_type: string;
  status: string;
  ocr_applied: boolean;
  created_at: string;
}

export interface DocumentAnalysisResponse {
  document_id: string;
  status: string;
  extracted_text_preview: string;
  total_characters: number;
  ocr_applied: boolean;
  metadata: ExtractedMetadata;
}

export interface DocumentValidationResponse {
  document_id: string;
  checklist_item_id?: string;
  validation_status: "VALID" | "INVALID" | "NEEDS_REVIEW";
  score: number;
  checks: ValidationCheckItem[];
  failure_reasons: string[];
  checklist_item_status?: string;
  validated_at: string;
}

export interface DocumentDetailResponse {
  document_id: string;
  business_id: string;
  checklist_item_id?: string;
  filename: string;
  file_size: number;
  mime_type: string;
  status: string;
  ocr_applied: boolean;
  metadata?: ExtractedMetadata;
  latest_validation?: DocumentValidationResponse;
  created_at: string;
  updated_at: string;
}

// ─── Applications ─────────────────────────────────────────────────────────────

export type ApplicationState =
  | "DRAFT"
  | "SUBMITTED"
  | "DOCUMENT_REVIEW"
  | "DEPARTMENT_REVIEW"
  | "QUERY_RAISED"
  | "QUERY_RESPONDED"
  | "INSPECTION_PENDING"
  | "INSPECTION_COMPLETED"
  | "APPROVAL_PENDING"
  | "APPROVED"
  | "REJECTED"
  | "CLOSED";

export interface ApplicationResponse {
  id: string;
  application_number: string;
  business_id: string;
  business_profile_id?: string;
  approval_id: string;
  approval_name?: string;
  checklist_id?: string;
  status: ApplicationState;
  current_department_id?: string;
  current_department_name?: string;
  current_assigned_user?: string;
  submitted_at?: string;
  decided_at?: string;
  applicant_notes?: string;
  created_at: string;
  updated_at: string;
  allowed_actions: string[];
}

export interface TimelineEventResponse {
  event_id: string;
  application_id: string;
  title: string;
  description?: string;
  from_status?: string;
  to_status?: string;
  actor: string;
  event_type: string;
  created_at: string;
}

export interface ApplicationTimelineResponse {
  application_id: string;
  application_number: string;
  current_status: ApplicationState;
  events: TimelineEventResponse[];
  total_events: number;
}

// ─── SLA ─────────────────────────────────────────────────────────────────────

export type SLAStatus = "ON_TIME" | "APPROACHING" | "BREACHED";

export interface SLAMonitoringResponse {
  application_id: string;
  application_number: string;
  approval_id: string;
  approval_name: string;
  sla_days: number;
  sla_days_note: string;
  submitted_at: string;
  deadline: string;
  elapsed_days: number;
  remaining_days: number;
  elapsed_pct: number;
  sla_status: SLAStatus;
  is_breached: boolean;
  is_simulated: boolean;
  simulated_point_note?: string;
  completed_at?: string;
}

// ─── Risk ─────────────────────────────────────────────────────────────────────

export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";

export interface ContributingFactor {
  factor: string;
  impact: number;
  explanation: string;
  source_data: string;
}

export interface RiskAssessmentResponse {
  application_id: string;
  application_number: string;
  approval_name: string;
  risk_score: number;
  risk_level: RiskLevel;
  contributing_factors: ContributingFactor[];
  recommended_actions: string[];
  evaluated_at: string;
  is_demo_prediction: boolean;
  disclaimer: string;
}

// ─── API Functions ────────────────────────────────────────────────────────────

export async function createOrGetBusiness(payload: BusinessRegistrationPayload) {
  const res = await fetch(`${API_BASE_URL}/businesses`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to create business.");
  }
  return (await res.json()).data;
}

export async function submitBusinessProfile(payload: BusinessProfilePayload) {
  const res = await fetch(`${API_BASE_URL}/business-profiles`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to save business profile.");
  }
  return (await res.json()).data;
}

export async function identifyApprovals(
  business_id: string,
  business_profile_id: string
): Promise<ApprovalIdentificationResult> {
  const res = await fetch(`${API_BASE_URL}/approval-identification`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ business_id, business_profile_id }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to identify approvals.");
  }
  return (await res.json()).data;
}

export async function generateChecklist(
  business_id: string,
  business_profile_id?: string
): Promise<ChecklistResponse> {
  const res = await fetch(`${API_BASE_URL}/checklists/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ business_id, business_profile_id }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to generate checklist.");
  }
  return (await res.json()).data;
}

export async function getChecklist(business_id: string): Promise<ChecklistResponse> {
  const res = await fetch(`${API_BASE_URL}/checklists/${business_id}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to retrieve checklist.");
  }
  return (await res.json()).data;
}

export async function uploadDocument(
  business_id: string,
  checklist_item_id: string | undefined,
  file: File
): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("business_id", business_id);
  if (checklist_item_id) formData.append("checklist_item_id", checklist_item_id);
  formData.append("file", file);
  const res = await fetch(`${API_BASE_URL}/documents/upload`, { method: "POST", body: formData });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to upload document.");
  }
  return (await res.json()).data;
}

export async function analyzeDocument(document_id: string): Promise<DocumentAnalysisResponse> {
  const res = await fetch(`${API_BASE_URL}/documents/${document_id}/analyze`, { method: "POST" });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to analyze document.");
  }
  return (await res.json()).data;
}

export async function validateDocument(document_id: string): Promise<DocumentValidationResponse> {
  const res = await fetch(`${API_BASE_URL}/documents/${document_id}/validate`, { method: "POST" });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to validate document.");
  }
  return (await res.json()).data;
}

export async function listBusinessDocuments(business_id: string): Promise<DocumentDetailResponse[]> {
  const res = await fetch(`${API_BASE_URL}/documents/${business_id}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to list documents.");
  }
  return (await res.json()).data;
}

// ─── Application Tracking ─────────────────────────────────────────────────────

export async function createApplication(payload: {
  business_id: string;
  approval_id: string;
  business_profile_id?: string;
  checklist_id?: string;
  applicant_notes?: string;
}): Promise<ApplicationResponse> {
  const res = await fetch(`${API_BASE_URL}/applications`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to create application.");
  }
  return (await res.json()).data;
}

export async function submitApplication(application_id: string): Promise<ApplicationResponse> {
  const res = await fetch(`${API_BASE_URL}/applications/${application_id}/submit`, {
    method: "POST",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to submit application.");
  }
  return (await res.json()).data;
}

export async function getApplication(application_id: string): Promise<ApplicationResponse> {
  const res = await fetch(`${API_BASE_URL}/applications/${application_id}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to retrieve application.");
  }
  return (await res.json()).data;
}

export async function getApplicationTimeline(
  application_id: string
): Promise<ApplicationTimelineResponse> {
  const res = await fetch(`${API_BASE_URL}/applications/${application_id}/timeline`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to retrieve timeline.");
  }
  return (await res.json()).data;
}

export async function getApplicationSLA(application_id: string): Promise<SLAMonitoringResponse> {
  const res = await fetch(`${API_BASE_URL}/applications/${application_id}/sla`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to retrieve SLA data.");
  }
  return (await res.json()).data;
}

export async function getApplicationRisk(
  application_id: string
): Promise<RiskAssessmentResponse> {
  const res = await fetch(`${API_BASE_URL}/applications/${application_id}/risk`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error?.message || err.detail || "Failed to retrieve risk assessment.");
  }
  return (await res.json()).data;
}
