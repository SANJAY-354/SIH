import pytest
from app.domains.regulations.engine import DeterministicRuleEngine
from app.domains.regulations.models import RegulatoryCondition, RegulatoryRule


def test_deterministic_rule_engine_condition_operators():
    # EQUALS
    c_eq = RegulatoryCondition(field_name="industry", operator="EQUALS", expected_value="chemical")
    m, _ = DeterministicRuleEngine.evaluate_condition(c_eq, {"industry": "Chemical"})
    assert m is True

    m_fail, _ = DeterministicRuleEngine.evaluate_condition(c_eq, {"industry": "textile"})
    assert m_fail is False

    # IS_TRUE / IS_FALSE
    c_true = RegulatoryCondition(field_name="hazardous_materials", operator="IS_TRUE", expected_value="true")
    m, _ = DeterministicRuleEngine.evaluate_condition(c_true, {"hazardous_materials": True})
    assert m is True

    m_str, _ = DeterministicRuleEngine.evaluate_condition(c_true, {"hazardous_materials": "yes"})
    assert m_str is True

    m_false, _ = DeterministicRuleEngine.evaluate_condition(c_true, {"hazardous_materials": False})
    assert m_false is False

    # IN
    c_in = RegulatoryCondition(field_name="location_state", operator="IN", expected_value="Tamil Nadu, Gujarat, Maharashtra")
    m_in, _ = DeterministicRuleEngine.evaluate_condition(c_in, {"location_state": "Tamil Nadu"})
    assert m_in is True

    m_in_fail, _ = DeterministicRuleEngine.evaluate_condition(c_in, {"location_state": "Kerala"})
    assert m_in_fail is False

    # Numeric comparisons
    c_gte = RegulatoryCondition(field_name="investment", operator="GREATER_THAN_EQUAL", expected_value="10000000")
    m_gte, _ = DeterministicRuleEngine.evaluate_condition(c_gte, {"investment": 50000000})
    assert m_gte is True

    m_gte_fail, _ = DeterministicRuleEngine.evaluate_condition(c_gte, {"investment": 5000000})
    assert m_gte_fail is False


def test_deterministic_rule_engine_compound_rule():
    rule = RegulatoryRule(
        rule_id="RULE_TEST_CHEM_LARGE_HAZ",
        regulation_id="reg-123",
        approval_id="appr-456",
        name="Test Environmental Clearance Rule",
        reason="Chemical + Large + Hazardous triggers Environmental Clearance",
        source_reference="DEMO-TEST-REF",
        priority=1,
        is_active=True,
    )
    rule.conditions = [
        RegulatoryCondition(field_name="industry", operator="EQUALS", expected_value="chemical"),
        RegulatoryCondition(field_name="project_size", operator="EQUALS", expected_value="large"),
        RegulatoryCondition(field_name="hazardous_materials", operator="IS_TRUE", expected_value="true"),
    ]

    # Matching profile
    profile_match = {
        "industry": "chemical",
        "project_size": "large",
        "hazardous_materials": True,
    }
    result = DeterministicRuleEngine.evaluate_rule(rule, profile_match)
    assert result.matched is True
    assert len(result.triggering_conditions) == 3
    assert result.approval_id == "appr-456"

    # Non-matching profile (medium size)
    profile_no_match = {
        "industry": "chemical",
        "project_size": "medium",
        "hazardous_materials": True,
    }
    result_fail = DeterministicRuleEngine.evaluate_rule(rule, profile_no_match)
    assert result_fail.matched is False
