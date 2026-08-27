from typing import List, Optional
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class Regulation(Base, UUIDMixin, TimestampMixin):
    """Statutory act, rulebook, notification, or regulatory mandate."""

    __tablename__ = "regulations"

    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    jurisdiction: Mapped[str] = mapped_column(String(50), default="NATIONAL", nullable=False)  # NATIONAL, STATE
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    rules: Mapped[List["RegulatoryRule"]] = relationship(
        "RegulatoryRule", back_populates="regulation", cascade="all, delete-orphan"
    )


class RegulatoryRule(Base, UUIDMixin, TimestampMixin):
    """Deterministic logic rule mapping business characteristics to an approval requirement."""

    __tablename__ = "regulatory_rules"

    rule_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    regulation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("regulations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    approval_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    regulation: Mapped["Regulation"] = relationship("Regulation", back_populates="rules")
    approval: Mapped["app.domains.approvals.models.Approval"] = relationship(
        "app.domains.approvals.models.Approval"
    )
    conditions: Mapped[List["RegulatoryCondition"]] = relationship(
        "RegulatoryCondition", back_populates="rule", cascade="all, delete-orphan"
    )


class RegulatoryCondition(Base, UUIDMixin, TimestampMixin):
    """Single predicate clause that must evaluate to True for the parent rule to trigger."""

    __tablename__ = "regulatory_conditions"

    rule_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("regulatory_rules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    field_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # industry, project_size, hazardous_materials, location_state, investment, operational_stage
    operator: Mapped[str] = mapped_column(
        String(50), default="EQUALS", nullable=False
    )  # EQUALS, NOT_EQUALS, IN, CONTAINS, GREATER_THAN_EQUAL, LESS_THAN_EQUAL, IS_TRUE, IS_FALSE
    expected_value: Mapped[str] = mapped_column(
        Text, nullable=False
    )  # Serialized expected value (e.g. "chemical", "large", "true", "50000000", "Tamil Nadu")

    # Relationships
    rule: Mapped["RegulatoryRule"] = relationship("RegulatoryRule", back_populates="conditions")
