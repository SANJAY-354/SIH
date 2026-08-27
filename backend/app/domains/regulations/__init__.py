"""Regulations domain module."""

from app.domains.regulations.engine import (
    DeterministicRuleEngine,
    RuleMatchResult,
)
from app.domains.regulations.models import (
    Regulation,
    RegulatoryCondition,
    RegulatoryRule,
)
from app.domains.regulations.repository import (
    RegulationRepository,
    RegulatoryRuleRepository,
)
from app.domains.regulations.schemas import (
    RegulationBase,
    RegulationResponse,
    RegulatoryConditionBase,
    RegulatoryConditionResponse,
    RegulatoryRuleBase,
    RegulatoryRuleResponse,
)
from app.domains.regulations.seed import seed_regulatory_prototype_data

__all__ = [
    "Regulation",
    "RegulatoryRule",
    "RegulatoryCondition",
    "RegulationBase",
    "RegulationResponse",
    "RegulatoryRuleBase",
    "RegulatoryRuleResponse",
    "RegulatoryConditionBase",
    "RegulatoryConditionResponse",
    "RegulationRepository",
    "RegulatoryRuleRepository",
    "DeterministicRuleEngine",
    "RuleMatchResult",
    "seed_regulatory_prototype_data",
]
