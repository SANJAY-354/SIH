from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_db
from app.domains.approvals.repository import ApprovalRepository
from app.domains.businesses.repository import BusinessProfileRepository, BusinessRepository
from app.domains.checklists.repository import ChecklistItemRepository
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
)
from app.domains.documents.service import IDPService
from app.schemas.base import ResponseEnvelope

router = APIRouter(prefix="/documents", tags=["Intelligent Document Processing (IDP)"])


def get_idp_service(db: AsyncSession = Depends(get_async_db)) -> IDPService:
    return IDPService(
        doc_repo=DocumentRepository(db),
        val_repo=DocumentValidationRepository(db),
        audit_repo=AuditLogRepository(db),
        biz_repo=BusinessRepository(db),
        profile_repo=BusinessProfileRepository(db),
        checklist_item_repo=ChecklistItemRepository(db),
        approval_repo=ApprovalRepository(db),
    )


@router.post(
    "/upload",
    response_model=ResponseEnvelope[DocumentUploadResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload compliance document for a business and checklist item",
)
async def upload_document(
    business_id: str = Form(..., description="Unique ID of the enterprise"),
    checklist_item_id: Optional[str] = Form(None, description="Optional target checklist item ID"),
    file: UploadFile = File(..., description="PDF or image evidence file"),
    service: IDPService = Depends(get_idp_service),
) -> ResponseEnvelope[DocumentUploadResponse]:
    result = await service.upload_document(
        file=file,
        business_id=business_id,
        checklist_item_id=checklist_item_id,
    )
    return ResponseEnvelope(
        success=True,
        data=result,
        message="Document uploaded successfully.",
    )


@router.post(
    "/{document_id}/analyze",
    response_model=ResponseEnvelope[DocumentAnalysisResponse],
    status_code=status.HTTP_200_OK,
    summary="Perform OCR and metadata extraction on an uploaded document",
)
async def analyze_document(
    document_id: str,
    service: IDPService = Depends(get_idp_service),
) -> ResponseEnvelope[DocumentAnalysisResponse]:
    result = await service.analyze_document(document_id)
    return ResponseEnvelope(
        success=True,
        data=result,
        message="Document text and metadata extracted successfully.",
    )


@router.post(
    "/{document_id}/validate",
    response_model=ResponseEnvelope[DocumentValidationResponse],
    status_code=status.HTTP_200_OK,
    summary="Validate document against business profile and checklist requirements",
)
async def validate_document(
    document_id: str,
    service: IDPService = Depends(get_idp_service),
) -> ResponseEnvelope[DocumentValidationResponse]:
    result = await service.validate_document(document_id)
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"Document validated with status: {result.validation_status.value}.",
    )


@router.get(
    "/{business_id}",
    response_model=ResponseEnvelope[List[DocumentDetailResponse]],
    status_code=status.HTTP_200_OK,
    summary="List all uploaded documents and validation history for a business",
)
async def list_business_documents(
    business_id: str,
    service: IDPService = Depends(get_idp_service),
) -> ResponseEnvelope[List[DocumentDetailResponse]]:
    result = await service.list_documents_for_business(business_id)
    return ResponseEnvelope(
        success=True,
        data=result,
        message=f"Retrieved {len(result)} documents.",
    )


@router.get(
    "/{document_id}/validation",
    response_model=ResponseEnvelope[DocumentValidationResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve validation report for a specific document",
)
async def get_document_validation(
    document_id: str,
    service: IDPService = Depends(get_idp_service),
) -> ResponseEnvelope[DocumentValidationResponse]:
    result = await service.get_document_validation(document_id)
    return ResponseEnvelope(
        success=True,
        data=result,
        message="Validation report retrieved.",
    )
