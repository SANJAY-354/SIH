"""Intelligent Document Processing (IDP) and Checklist Validation domain module."""

from app.domains.documents.models import AuditLog, Document, DocumentValidationResult
from app.domains.documents.repository import (
    AuditLogRepository,
    DocumentRepository,
    DocumentValidationRepository,
)
from app.domains.documents.router import router as documents_router
from app.domains.documents.schemas import (
    AuditLogResponse,
    DocumentAnalysisResponse,
    DocumentDetailResponse,
    DocumentUploadResponse,
    DocumentValidationResponse,
    DocumentValidationStatus,
    ExtractedMetadata,
    ValidationCheckItem,
)
from app.domains.documents.service import IDPService

__all__ = [
    "Document",
    "DocumentValidationResult",
    "AuditLog",
    "DocumentUploadResponse",
    "DocumentAnalysisResponse",
    "DocumentValidationResponse",
    "DocumentDetailResponse",
    "AuditLogResponse",
    "ExtractedMetadata",
    "ValidationCheckItem",
    "DocumentValidationStatus",
    "DocumentRepository",
    "DocumentValidationRepository",
    "AuditLogRepository",
    "IDPService",
    "documents_router",
]
