from enum import Enum
from typing import List, Optional
from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class ChecklistItemStatus(str, Enum):
    MISSING = "MISSING"
    UPLOADED = "UPLOADED"
    VALID = "VALID"
    INVALID = "INVALID"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class Checklist(Base, UUIDMixin, TimestampMixin):
    """Customised compliance checklist generated for a specific business and profile."""

    __tablename__ = "checklists"

    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    business_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="ACTIVE", nullable=False)

    # Relationships
    business: Mapped["app.domains.businesses.models.Business"] = relationship(
        "app.domains.businesses.models.Business", back_populates="checklists"
    )
    items: Mapped[List["ChecklistItem"]] = relationship(
        "ChecklistItem", back_populates="checklist", cascade="all, delete-orphan"
    )


class ChecklistItem(Base, UUIDMixin, TimestampMixin):
    """Specific document or statutory compliance item in a business's checklist."""

    __tablename__ = "checklist_items"

    checklist_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("checklists.id", ondelete="CASCADE"), nullable=False, index=True
    )
    approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_type: Mapped[str] = mapped_column(String(50), default="DOCUMENT", nullable=False)
    requirement_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), default=ChecklistItemStatus.MISSING.value, nullable=False
    )
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    checklist: Mapped["Checklist"] = relationship("Checklist", back_populates="items")
    approval: Mapped["app.domains.approvals.models.Approval"] = relationship(
        "app.domains.approvals.models.Approval"
    )
