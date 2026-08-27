from typing import List, Optional
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class Authority(Base, UUIDMixin, TimestampMixin):
    """Regulatory or statutory governing body (e.g., TNPCB, CPCB, PESO, MoEFCC)."""

    __tablename__ = "authorities"

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    jurisdiction_level: Mapped[str] = mapped_column(String(50), default="STATE", nullable=False)  # CENTRAL, STATE, LOCAL
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    website_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    approvals: Mapped[List["Approval"]] = relationship(
        "Approval", back_populates="authority", cascade="all, delete-orphan"
    )


class Approval(Base, UUIDMixin, TimestampMixin):
    """Regulatory permit, license, clearance, or statutory approval."""

    __tablename__ = "approvals"

    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    authority_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("authorities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False)  # Environmental, Safety, Operational, Labor
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    validity_period_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    renewal_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    inspection_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)

    # Relationships
    authority: Mapped["Authority"] = relationship("Authority", back_populates="approvals")
    requirements: Mapped[List["ApprovalRequirement"]] = relationship(
        "ApprovalRequirement", back_populates="approval", cascade="all, delete-orphan"
    )
    dependencies: Mapped[List["ApprovalDependency"]] = relationship(
        "ApprovalDependency",
        foreign_keys="ApprovalDependency.approval_id",
        back_populates="approval",
        cascade="all, delete-orphan",
    )


class ApprovalRequirement(Base, UUIDMixin, TimestampMixin):
    """Specific document, form, fee, or compliance evidence required for an approval."""

    __tablename__ = "approval_requirements"

    approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_type: Mapped[str] = mapped_column(
        String(50), default="DOCUMENT", nullable=False
    )  # DOCUMENT, FORM, FEE, SITE_INSPECTION
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)

    # Relationships
    approval: Mapped["Approval"] = relationship("Approval", back_populates="requirements")


class ApprovalDependency(Base, UUIDMixin, TimestampMixin):
    """Prerequisite relationship between statutory approvals."""

    __tablename__ = "approval_dependencies"

    approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    depends_on_approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dependency_type: Mapped[str] = mapped_column(
        String(50), default="PREREQUISITE", nullable=False
    )  # PREREQUISITE, CONCURRENT
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    approval: Mapped["Approval"] = relationship(
        "Approval", foreign_keys=[approval_id], back_populates="dependencies"
    )
    depends_on_approval: Mapped["Approval"] = relationship(
        "Approval", foreign_keys=[depends_on_approval_id]
    )


class BusinessApproval(Base, UUIDMixin, TimestampMixin):
    """Association table mapping identified approvals to a Business and BusinessProfile."""

    __tablename__ = "business_approvals"

    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    business_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rule_id: Mapped[str] = mapped_column(String(100), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    triggering_conditions: Mapped[str] = mapped_column(Text, nullable=False)  # JSON-serialized list of strings
    status: Mapped[str] = mapped_column(String(50), default="IDENTIFIED", nullable=False)

    # Relationships
    business: Mapped["app.domains.businesses.models.Business"] = relationship(
        "app.domains.businesses.models.Business", back_populates="approvals"
    )
    approval: Mapped["Approval"] = relationship("Approval")
