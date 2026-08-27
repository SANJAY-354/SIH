from datetime import datetime, timezone
import json
import logging
import os
import uuid
from typing import List, Optional
from fastapi import UploadFile
from app.core.config import settings
from app.core.errors import EntityNotFoundError
from app.domains.approvals.repository import ApprovalRepository
from app.domains.businesses.repository import BusinessProfileRepository, BusinessRepository
from app.domains.checklists.models import ChecklistItemStatus
from app.domains.checklists.repository import ChecklistItemRepository
from app.domains.documents.extractor import DocumentFieldExtractor, DocumentTextExtractor
from app.domains.documents.models import Document, DocumentValidationResult
from app.domains.documents.repository import (
    AuditLogRepository,
    DocumentRepository,
    DocumentValidationRepository,
)
from app.domains.documents.schemas import (
    DocumentAnalysisResponse,
    DocumentDetailResponse,
    DocumentUploadResponse,
    DocumentValidationResponse,
    DocumentValidationStatus,
    ExtractedMetadata,
    ValidationCheckItem,
)
from app.domains.documents.validator import DeterministicDocumentValidator

logger = logging.getLogger(__name__)


class IDPService:
    def __init__(
        self,
        doc_repo: DocumentRepository,
        val_repo: DocumentValidationRepository,
        audit_repo: AuditLogRepository,
        biz_repo: BusinessRepository,
        profile_repo: BusinessProfileRepository,
        checklist_item_repo: ChecklistItemRepository,
        approval_repo: ApprovalRepository,
    ):
        self.doc_repo = doc_repo
        self.val_repo = val_repo
        self.audit_repo = audit_repo
        self.biz_repo = biz_repo
        self.profile_repo = profile_repo
        self.checklist_item_repo = checklist_item_repo
        self.approval_repo = approval_repo

    async def upload_document(
        self,
        file: UploadFile,
        business_id: str,
        checklist_item_id: Optional[str] = None,
        actor: str = "applicant",
    ) -> DocumentUploadResponse:
        # 1. Validate business exists
        biz = await self.biz_repo.get_by_id(business_id)
        if not biz:
            raise EntityNotFoundError("Business", business_id)

        # 2. If checklist_item_id given, validate it exists
        if checklist_item_id:
            chk_item = await self.checklist_item_repo.get_by_id(checklist_item_id)
            if not chk_item:
                raise EntityNotFoundError("ChecklistItem", checklist_item_id)

        # 3. Read and store file on disk
        file_bytes = await file.read()
        file_size = len(file_bytes)
        filename = file.filename or "uploaded_document.pdf"
        mime_type = file.content_type or "application/pdf"

        storage_dir = os.path.join(settings.DOCUMENT_STORAGE_DIR, business_id)
        os.makedirs(storage_dir, exist_ok=True)
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        file_path = os.path.join(storage_dir, unique_filename)

        with open(file_path, "wb") as f:
            f.write(file_bytes)

        # 4. Save Document database record
        doc = Document(
            business_id=business_id,
            checklist_item_id=checklist_item_id,
            filename=filename,
            file_path=file_path,
            file_size=file_size,
            mime_type=mime_type,
            status="UPLOADED",
            ocr_applied=False,
        )
        self.doc_repo.db.add(doc)
        await self.doc_repo.db.flush()

        # 5. Update ChecklistItem status from MISSING to UPLOADED
        if checklist_item_id:
            await self.checklist_item_repo.update_status(
                item_id=checklist_item_id,
                status=ChecklistItemStatus.UPLOADED.value,
                comments=f"Document uploaded: {filename}",
            )

        # 6. Write AuditLog entry
        await self.audit_repo.log_event(
            business_id=business_id,
            entity_type="DOCUMENT",
            entity_id=doc.id,
            action="DOCUMENT_UPLOADED",
            actor=actor,
            previous_state="MISSING" if checklist_item_id else None,
            new_state="UPLOADED",
            details={
                "filename": filename,
                "file_size": file_size,
                "checklist_item_id": checklist_item_id,
            },
        )

        return DocumentUploadResponse(
            document_id=doc.id,
            business_id=doc.business_id,
            checklist_item_id=doc.checklist_item_id,
            filename=doc.filename,
            file_size=doc.file_size,
            mime_type=doc.mime_type,
            status=doc.status,
            ocr_applied=doc.ocr_applied,
            created_at=doc.created_at,
        )

    async def analyze_document(
        self, document_id: str, actor: str = "system_idp_engine"
    ) -> DocumentAnalysisResponse:
        doc = await self.doc_repo.get_by_id(document_id)
        if not doc:
            raise EntityNotFoundError("Document", document_id)

        # 1. Read file bytes
        if not os.path.exists(doc.file_path):
            raise FileNotFoundError(f"Stored file for document '{document_id}' not found on disk.")

        with open(doc.file_path, "rb") as f:
            file_bytes = f.read()

        # 2. Extract raw text with automatic OCR fallback
        extracted_text, ocr_applied = await DocumentTextExtractor.extract_text(
            file_bytes=file_bytes,
            filename=doc.filename,
            mime_type=doc.mime_type,
        )

        # 3. Extract structured statutory fields
        metadata = await DocumentFieldExtractor.extract_fields(extracted_text, doc.filename)

        # 4. Update Document record
        doc.extracted_text = extracted_text
        doc.ocr_applied = ocr_applied
        doc.status = "ANALYZED"
        doc.extracted_metadata = metadata.model_dump_json()
        await self.doc_repo.db.flush()

        # 5. Write AuditLog
        await self.audit_repo.log_event(
            business_id=doc.business_id,
            entity_type="DOCUMENT",
            entity_id=doc.id,
            action="DOCUMENT_ANALYZED",
            actor=actor,
            previous_state="UPLOADED",
            new_state="ANALYZED",
            details={
                "ocr_applied": ocr_applied,
                "text_length": len(extracted_text),
                "extracted_fields": metadata.model_dump(),
            },
        )

        preview = extracted_text[:300] + ("..." if len(extracted_text) > 300 else "")

        return DocumentAnalysisResponse(
            document_id=doc.id,
            status=doc.status,
            extracted_text_preview=preview,
            total_characters=len(extracted_text),
            ocr_applied=ocr_applied,
            metadata=metadata,
        )

    async def validate_document(
        self, document_id: str, actor: str = "compliance_validator"
    ) -> DocumentValidationResponse:
        doc = await self.doc_repo.get_by_id(document_id)
        if not doc:
            raise EntityNotFoundError("Document", document_id)

        # 1. Ensure document has been analyzed
        if doc.status == "UPLOADED" or not doc.extracted_metadata:
            await self.analyze_document(document_id, actor=actor)
            doc = await self.doc_repo.get_by_id(document_id)

        metadata_dict = json.loads(doc.extracted_metadata or "{}")  # type: ignore
        metadata = ExtractedMetadata(**metadata_dict)

        # 2. Load Business and active Profile
        biz = await self.biz_repo.get_by_id(doc.business_id)
        if not biz:
            raise EntityNotFoundError("Business", doc.business_id)

        profile = await self.profile_repo.get_active_by_business_id(doc.business_id)

        # 3. Load ChecklistItem & Approval if linked
        chk_item = None
        approval_obj = None
        if doc.checklist_item_id:
            chk_item = await self.checklist_item_repo.get_by_id(doc.checklist_item_id)
            if chk_item and chk_item.approval_id:
                approval_obj = await self.approval_repo.get_with_details(chk_item.approval_id)

        # 4. Perform deterministic validation
        val_status, score, checks, failure_reasons = (
            DeterministicDocumentValidator.validate_document(
                metadata=metadata,
                raw_text=doc.extracted_text or "",
                business=biz,
                profile=profile,
                checklist_item=chk_item,
                approval=approval_obj,
            )
        )

        # 5. Persist DocumentValidationResult
        val_result = DocumentValidationResult(
            document_id=doc.id,
            checklist_item_id=doc.checklist_item_id,
            validation_status=val_status.value,
            score=score,
            checks_summary=json.dumps([c.model_dump() for c in checks]),
            failure_reasons=json.dumps(failure_reasons),
        )
        self.val_repo.db.add(val_result)

        doc.status = "VALIDATED"
        await self.doc_repo.db.flush()

        # 6. Update ChecklistItem status
        new_chk_status = None
        if chk_item:
            prev_status = chk_item.status
            if val_status == DocumentValidationStatus.VALID:
                new_chk_status = ChecklistItemStatus.VALID.value
            elif val_status == DocumentValidationStatus.INVALID:
                new_chk_status = ChecklistItemStatus.INVALID.value
            else:
                new_chk_status = ChecklistItemStatus.NEEDS_REVIEW.value

            await self.checklist_item_repo.update_status(
                item_id=chk_item.id,
                status=new_chk_status,
                comments=f"Validation {val_status.value} (Score: {score}). Reasons: {', '.join(failure_reasons) or 'All checks passed.'}",
            )

            # 7. Write AuditLog entry for checklist item transition
            await self.audit_repo.log_event(
                business_id=doc.business_id,
                entity_type="CHECKLIST_ITEM",
                entity_id=chk_item.id,
                action="CHECKLIST_ITEM_VALIDATED",
                actor=actor,
                previous_state=prev_status,
                new_state=new_chk_status,
                details={
                    "document_id": doc.id,
                    "validation_status": val_status.value,
                    "score": score,
                    "failure_reasons": failure_reasons,
                },
            )

        # 8. Write AuditLog entry for document validation
        await self.audit_repo.log_event(
            business_id=doc.business_id,
            entity_type="DOCUMENT",
            entity_id=doc.id,
            action="DOCUMENT_VALIDATED",
            actor=actor,
            previous_state="ANALYZED",
            new_state=val_status.value,
            details={
                "validation_status": val_status.value,
                "score": score,
                "checklist_item_id": doc.checklist_item_id,
                "failure_reasons": failure_reasons,
            },
        )

        return DocumentValidationResponse(
            document_id=doc.id,
            checklist_item_id=doc.checklist_item_id,
            validation_status=val_status,
            score=score,
            checks=checks,
            failure_reasons=failure_reasons,
            checklist_item_status=new_chk_status,
            validated_at=datetime.now(timezone.utc),
        )

    async def list_documents_for_business(
        self, business_id: str
    ) -> List[DocumentDetailResponse]:
        docs = await self.doc_repo.list_by_business_id(business_id)
        responses: List[DocumentDetailResponse] = []

        for doc in docs:
            metadata = None
            if doc.extracted_metadata:
                try:
                    metadata = ExtractedMetadata(**json.loads(doc.extracted_metadata))
                except Exception:
                    pass

            latest_val = None
            if doc.validation_results:
                latest_res = sorted(doc.validation_results, key=lambda r: r.created_at, reverse=True)[0]
                checks_list = [ValidationCheckItem(**c) for c in json.loads(latest_res.checks_summary)]
                reasons_list = json.loads(latest_res.failure_reasons)
                latest_val = DocumentValidationResponse(
                    document_id=doc.id,
                    checklist_item_id=latest_res.checklist_item_id,
                    validation_status=DocumentValidationStatus(latest_res.validation_status),
                    score=latest_res.score,
                    checks=checks_list,
                    failure_reasons=reasons_list,
                    checklist_item_status=doc.checklist_item.status if doc.checklist_item else None,
                    validated_at=latest_res.validated_at,
                )

            responses.append(
                DocumentDetailResponse(
                    document_id=doc.id,
                    business_id=doc.business_id,
                    checklist_item_id=doc.checklist_item_id,
                    filename=doc.filename,
                    file_size=doc.file_size,
                    mime_type=doc.mime_type,
                    status=doc.status,
                    ocr_applied=doc.ocr_applied,
                    metadata=metadata,
                    latest_validation=latest_val,
                    created_at=doc.created_at,
                    updated_at=doc.updated_at,
                )
            )

        return responses

    async def get_document_validation(
        self, document_id: str
    ) -> DocumentValidationResponse:
        doc = await self.doc_repo.get_by_id(document_id)
        if not doc:
            raise EntityNotFoundError("Document", document_id)

        val_result = await self.val_repo.get_latest_by_document_id(document_id)
        if not val_result:
            raise EntityNotFoundError("Validation Result for Document", document_id)

        checks_list = [ValidationCheckItem(**c) for c in json.loads(val_result.checks_summary)]
        reasons_list = json.loads(val_result.failure_reasons)

        chk_status = None
        if doc.checklist_item_id:
            chk = await self.checklist_item_repo.get_by_id(doc.checklist_item_id)
            if chk:
                chk_status = chk.status

        return DocumentValidationResponse(
            document_id=doc.id,
            checklist_item_id=val_result.checklist_item_id,
            validation_status=DocumentValidationStatus(val_result.validation_status),
            score=val_result.score,
            checks=checks_list,
            failure_reasons=reasons_list,
            checklist_item_status=chk_status,
            validated_at=val_result.validated_at,
        )
