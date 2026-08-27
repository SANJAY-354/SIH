from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RuleEvaluationResult(BaseModel):
    """Result of evaluating a single compliance rule."""

    rule_id: str
    rule_name: str
    passed: bool
    score: float = Field(ge=0.0, le=1.0, default=1.0)
    details: Dict[str, Any] = Field(default_factory=dict)
    remediation_suggestion: Optional[str] = None


class RuleSetEvaluationReport(BaseModel):
    """Aggregate report of compliance rule evaluation."""

    total_rules: int
    passed_rules: int
    failed_rules: int
    overall_passed: bool
    results: List[RuleEvaluationResult] = Field(default_factory=list)


class ComplianceRule(ABC):
    """Abstract interface for a compliance rule."""

    rule_id: str
    rule_name: str
    description: str

    @abstractmethod
    async def evaluate(self, payload: Dict[str, Any]) -> RuleEvaluationResult:
        """Evaluate the rule against the provided entity or document payload."""
        pass


class ComplianceRuleEngine:
    """Rules engine coordinator to register and evaluate compliance rules."""

    def __init__(self) -> None:
        self._rules: Dict[str, ComplianceRule] = {}

    def register_rule(self, rule: ComplianceRule) -> None:
        self._rules[rule.rule_id] = rule

    async def evaluate_all(self, payload: Dict[str, Any]) -> RuleSetEvaluationReport:
        results: List[RuleEvaluationResult] = []
        for rule in self._rules.values():
            res = await rule.evaluate(payload)
            results.append(res)

        total = len(results)
        passed = sum(1 for r in results if r.passed)
        failed = total - passed
        return RuleSetEvaluationReport(
            total_rules=total,
            passed_rules=passed,
            failed_rules=failed,
            overall_passed=(failed == 0),
            results=results,
        )
