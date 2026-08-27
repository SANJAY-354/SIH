from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import Field
from app.schemas.base import BaseSchema


class DocumentValidationStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class ExtractedMetadata(BaseSchema):
    document_type: Optional[str] = Field(None, description="Classified statutory document type")
    organization_name: Optional[str] = Field(None, description="Extracted entity / enterprise name")
    document_number: Optional[str] = Field(None, description="Identification/certificate/file number")
    issuing_authority: Optional[str] = Field(None, description="Government or statutory authority name")
    issue_date: Optional[str] = Field(None, description="Extracted issuance date")
    expiry_date: Optional[str] = Field(None, description="Extracted expiration date if applicable")
    raw_confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class ValidationCheckItem(BaseSchema):
    check_name: str
    passed: bool
    reason: str
    severity: str = "ERROR"  # ERROR, WARNING, INFO


class DocumentUploadResponse(BaseSchema):
    document_id: str
    business_id: str
    checklist_item_id: Optional[str] = None
    filename: str
    file_size: int
    mime_type: str
    status: str
    ocr_applied: bool
    created_at: datetime


class DocumentAnalysisResponse(BaseSchema):
    document_id: str
    status: str
    extracted_text_preview: str
    total_characters: int
    ocr_applied: bool
    metadata: ExtractedMetadata


class DocumentValidationResponse(BaseSchema):
    document_id: str
    checklist_item_id: Optional[str] = None
    validation_status: DocumentValidationStatus
    score: float
    checks: List[ValidationCheckItem] = Field(default_factory=list)
    failure_reasons: List[str] = Field(default_factory=list)
    checklist_item_status: Optional[str] = None
    validated_at: datetime


class DocumentDetailResponse(BaseSchema):
    document_id: str
    business_id: str
    checklist_item_id: Optional[str] = None
    filename: str
    file_size: int
    mime_type: str
    status: str
    ocr_applied: bool
    metadata: Optional[ExtractedMetadata] = None
    latest_validation: Optional[DocumentValidationResponse] = None
    created_at: datetime
    updated_at: datetime


class AuditLogResponse(BaseSchema):
    id: str
    business_id: str
    entity_type: str
    entity_id: str
    action: str
    actor: str
    previous_state: Optional[str] = None
    new_state: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
