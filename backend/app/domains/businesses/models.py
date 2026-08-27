from typing import List, Optional
from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class Business(Base, UUIDMixin, TimestampMixin):
    """Represents an industrial enterprise or manufacturing entity."""

    __tablename__ = "businesses"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    legal_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    registration_number: Mapped[Optional[str]] = mapped_column(String(100), unique=True, nullable=True, index=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Relationships
    profiles: Mapped[List["BusinessProfile"]] = relationship(
        "BusinessProfile", back_populates="business", cascade="all, delete-orphan"
    )
    approvals: Mapped[List["BusinessApproval"]] = relationship(
        "app.domains.approvals.models.BusinessApproval", back_populates="business", cascade="all, delete-orphan"
    )
    checklists: Mapped[List["Checklist"]] = relationship(
        "app.domains.checklists.models.Checklist", back_populates="business", cascade="all, delete-orphan"
    )


class BusinessProfile(Base, UUIDMixin, TimestampMixin):
    """Operational parameters and characteristics of a specific industrial project/unit."""

    __tablename__ = "business_profiles"

    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    industry: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., chemical, textile, automotive
    location_state: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., Tamil Nadu, Maharashtra
    location_district: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    project_size: Mapped[str] = mapped_column(String(50), nullable=False)  # micro, small, medium, large
    investment: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # In local currency units / INR
    business_activity: Mapped[str] = mapped_column(Text, nullable=False)  # Detailed activity description
    hazardous_materials: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    operational_stage: Mapped[str] = mapped_column(String(50), default="pre-construction", nullable=False)  # pre-construction, construction, operation, expansion
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    business: Mapped["Business"] = relationship("Business", back_populates="profiles")
