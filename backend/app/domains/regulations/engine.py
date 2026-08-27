import json
import logging
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field
from app.domains.regulations.models import RegulatoryCondition, RegulatoryRule

logger = logging.getLogger(__name__)


class RuleMatchResult(BaseModel):
    """Encapsulates the deterministic evaluation outcome of a single regulatory rule."""

    rule_id: str
    rule_name: str
    approval_id: str
    regulation_id: str
    matched: bool
    reason: str
    source_reference: str
    triggering_conditions: List[str] = Field(default_factory=list)


class DeterministicRuleEngine:
    """Deterministic Rule Evaluator for Regulatory Intelligence & Approval Identification.

    Evaluates business profile parameters strictly against statutory condition predicates
    with zero hallucination or non-deterministic inference.
    """

    @classmethod
    def evaluate_condition(
        cls, condition: RegulatoryCondition, profile_data: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Evaluate a single RegulatoryCondition against the profile payload.

        Returns (matched: bool, explanation: str).
        """
        field_name = condition.field_name.lower().strip()
        actual_val = profile_data.get(field_name)
        expected_raw = condition.expected_value.strip()
        operator = condition.operator.upper().strip()

        condition_desc = f"{field_name} {operator} '{expected_raw}'"

        if actual_val is None:
            # Check if condition is specifically checking for false/none
            if operator == "IS_FALSE":
                return True, f"{field_name} is not set (evaluated as false)"
            return False, f"{field_name} is missing in business profile"

        # 1. Boolean checks
        if operator in ("IS_TRUE", "TRUE"):
            is_true = bool(actual_val) if isinstance(actual_val, bool) else str(actual_val).lower() in ("true", "1", "yes")
            return is_true, f"{field_name} is {actual_val} (expected TRUE)"

        if operator in ("IS_FALSE", "FALSE"):
            is_false = (not actual_val) if isinstance(actual_val, bool) else str(actual_val).lower() in ("false", "0", "no")
            return is_false, f"{field_name} is {actual_val} (expected FALSE)"

        # 2. String & Equality checks
        if operator in ("EQUALS", "EQ", "=="):
            if isinstance(actual_val, bool):
                exp_bool = expected_raw.lower() in ("true", "1", "yes")
                return (actual_val == exp_bool), condition_desc

            actual_str = str(actual_val).strip().lower()
            expected_str = expected_raw.lower()
            matched = (actual_str == expected_str)
            return matched, condition_desc

        if operator in ("NOT_EQUALS", "NEQ", "!="):
            actual_str = str(actual_val).strip().lower()
            expected_str = expected_raw.lower()
            matched = (actual_str != expected_str)
            return matched, condition_desc

        # 3. Membership checks (IN)
        if operator == "IN":
            try:
                allowed_list = json.loads(expected_raw)
                if not isinstance(allowed_list, list):
                    allowed_list = [i.strip() for i in expected_raw.split(",")]
            except Exception:
                allowed_list = [i.strip() for i in expected_raw.split(",")]

            allowed_normalized = [str(x).strip().lower() for x in allowed_list]
            actual_str = str(actual_val).strip().lower()
            matched = actual_str in allowed_normalized
            return matched, f"{field_name} ('{actual_val}') IN {allowed_list}"

        # 4. Substring check (CONTAINS)
        if operator == "CONTAINS":
            actual_str = str(actual_val).strip().lower()
            expected_str = expected_raw.lower()
            matched = expected_str in actual_str
            return matched, f"{field_name} contains '{expected_raw}'"

        # 5. Numeric comparisons
        if operator in ("GREATER_THAN_EQUAL", "GTE", ">="):
            try:
                act_num = float(actual_val)
                exp_num = float(expected_raw)
                matched = act_num >= exp_num
                return matched, f"{field_name} ({act_num}) >= {exp_num}"
            except (ValueError, TypeError):
                return False, f"Invalid numeric comparison on {field_name}"

        if operator in ("LESS_THAN_EQUAL", "LTE", "<="):
            try:
                act_num = float(actual_val)
                exp_num = float(expected_raw)
                matched = act_num <= exp_num
                return matched, f"{field_name} ({act_num}) <= {exp_num}"
            except (ValueError, TypeError):
                return False, f"Invalid numeric comparison on {field_name}"

        logger.warning("Unrecognized rule operator '%s'", operator)
        return False, f"Unsupported operator: {operator}"

    @classmethod
    def evaluate_rule(
        cls, rule: RegulatoryRule, profile_data: Dict[str, Any]
    ) -> RuleMatchResult:
        """Evaluate all conditions for a single rule. All conditions must pass (conjunction)."""
        if not rule.is_active:
            return RuleMatchResult(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                approval_id=rule.approval_id,
                regulation_id=rule.regulation_id,
                matched=False,
                reason="Rule is inactive",
                source_reference=rule.source_reference,
            )

        if not rule.conditions:
            # If a rule has no conditions, it does not trigger automatically
            return RuleMatchResult(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                approval_id=rule.approval_id,
                regulation_id=rule.regulation_id,
                matched=False,
                reason="Rule has no defined conditions",
                source_reference=rule.source_reference,
            )

        triggering_explanations: List[str] = []
        for cond in rule.conditions:
            matched, explanation = cls.evaluate_condition(cond, profile_data)
            if not matched:
                return RuleMatchResult(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    approval_id=rule.approval_id,
                    regulation_id=rule.regulation_id,
                    matched=False,
                    reason=f"Condition failed: {explanation}",
                    source_reference=rule.source_reference,
                )
            triggering_explanations.append(explanation)

        return RuleMatchResult(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            approval_id=rule.approval_id,
            regulation_id=rule.regulation_id,
            matched=True,
            reason=rule.reason,
            source_reference=rule.source_reference,
            triggering_conditions=triggering_explanations,
        )

    @classmethod
    def evaluate_all_rules(
        cls, rules: List[RegulatoryRule], profile_data: Dict[str, Any]
    ) -> List[RuleMatchResult]:
        """Evaluate profile against all rules, returning all matching rules."""
        matches: List[RuleMatchResult] = []
        # Sort rules by priority (lower number = higher priority)
        sorted_rules = sorted(rules, key=lambda r: r.priority)

        for rule in sorted_rules:
            result = cls.evaluate_rule(rule, profile_data)
            if result.matched:
                matches.append(result)

        return matches
