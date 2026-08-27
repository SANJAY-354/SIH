from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class Document(Base, UUIDMixin, TimestampMixin):
    """Uploaded compliance evidence, certificate, or statutory report."""

    __tablename__ = "documents"

    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    checklist_item_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("checklist_items.id", ondelete="SET NULL"), nullable=True, index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ocr_applied: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="UPLOADED", nullable=False)
    extracted_metadata: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON-serialized fields

    # Relationships
    business: Mapped["app.domains.businesses.models.Business"] = relationship(
        "app.domains.businesses.models.Business"
    )
    checklist_item: Mapped[Optional["app.domains.checklists.models.ChecklistItem"]] = relationship(
        "app.domains.checklists.models.ChecklistItem"
    )
    validation_results: Mapped[List["DocumentValidationResult"]] = relationship(
        "DocumentValidationResult", back_populates="document", cascade="all, delete-orphan"
    )


class DocumentValidationResult(Base, UUIDMixin, TimestampMixin):
    """Deterministic validation evaluation results for an uploaded document."""

    __tablename__ = "document_validation_results"

    document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    checklist_item_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("checklist_items.id", ondelete="SET NULL"), nullable=True, index=True
    )
    validation_status: Mapped[str] = mapped_column(String(50), nullable=False)  # VALID, INVALID, NEEDS_REVIEW
    score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    checks_summary: Mapped[str] = mapped_column(Text, nullable=False)  # JSON-serialized array of check details
    failure_reasons: Mapped[str] = mapped_column(Text, nullable=False)  # JSON-serialized array of reasons
    validated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    document: Mapped["Document"] = relationship("Document", back_populates="validation_results")
    checklist_item: Mapped[Optional["app.domains.checklists.models.ChecklistItem"]] = relationship(
        "app.domains.checklists.models.ChecklistItem"
    )


class AuditLog(Base, UUIDMixin):
    """Immutable audit trail for compliance document and checklist state changes."""

    __tablename__ = "audit_logs"

    business_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)  # DOCUMENT, CHECKLIST_ITEM
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    actor: Mapped[str] = mapped_column(String(255), default="system", nullable=False)
    previous_state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    new_state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON-serialized audit metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
