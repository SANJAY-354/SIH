import pytest
from typing import Any, Dict
from app.rules.engine import (
    ComplianceRule,
    ComplianceRuleEngine,
    RuleEvaluationResult,
)


class EmissionLimitRule(ComplianceRule):
    rule_id = "ENV-001"
    rule_name = "Emission Limit Threshold"
    description = "Checks that CO2 emissions are below threshold"

    async def evaluate(self, payload: Dict[str, Any]) -> RuleEvaluationResult:
        emission_level = payload.get("co2_ppm", 0)
        passed = emission_level <= 500
        return RuleEvaluationResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            passed=passed,
            score=1.0 if passed else 0.0,
            details={"co2_ppm": emission_level, "threshold": 500},
            remediation_suggestion=None if passed else "Install carbon scrubbers.",
        )


@pytest.mark.asyncio
async def test_compliance_rule_engine():
    engine = ComplianceRuleEngine()
    engine.register_rule(EmissionLimitRule())

    # Passing payload
    report_pass = await engine.evaluate_all({"co2_ppm": 350})
    assert report_pass.overall_passed is True
    assert report_pass.total_rules == 1
    assert report_pass.passed_rules == 1
    assert report_pass.failed_rules == 0

    # Failing payload
    report_fail = await engine.evaluate_all({"co2_ppm": 750})
    assert report_fail.overall_passed is False
    assert report_fail.passed_rules == 0
    assert report_fail.failed_rules == 1
    assert report_fail.results[0].remediation_suggestion == "Install carbon scrubbers."
