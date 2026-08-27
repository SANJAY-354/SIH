from typing import List, Tuple
from app.domains.risk.features import RiskFeatureVector
from app.domains.risk.schemas import ContributingFactor, RiskLevel


class DeterministicRiskScorer:
    """Configurable deterministic rule-based scoring engine for delay risk assessment.

    Designed with standard modular interfaces so it can be seamlessly upgraded to an ML model.
    """

    # Configurable prototype point contributions
    WEIGHT_SLA_CONSUMPTION = 20
    WEIGHT_SLA_BREACH = 35
    WEIGHT_MISSING_DOCS = 20
    WEIGHT_UNRESOLVED_QUERY = 20
    WEIGHT_INSPECTION_PENDING = 25
    WEIGHT_STAGE_DELAY = 15

    # Risk level boundaries
    THRESHOLD_MEDIUM = 40
    THRESHOLD_HIGH = 70

    @classmethod
    def evaluate_risk(
        cls, features: RiskFeatureVector
    ) -> Tuple[int, RiskLevel, List[ContributingFactor]]:
        """Evaluates features and returns (risk_score, risk_level, contributing_factors)."""
        raw_score = 0
        factors: List[ContributingFactor] = []

        # -------------------------------------------------------------------
        # 1. SLA Consumption Factor
        # -------------------------------------------------------------------
        if features.is_sla_breached:
            impact = cls.WEIGHT_SLA_BREACH
            raw_score += impact
            factors.append(
                ContributingFactor(
                    factor="SLA Breached",
                    impact=impact,
                    explanation=f"Application has exceeded its statutory turnaround time ({features.elapsed_days:.1f}d elapsed vs {features.sla_days}d target).",
                    source_data=f"elapsed_days={features.elapsed_days:.1f}, sla_days={features.sla_days}, elapsed_pct={features.elapsed_pct:.3f}",
                )
            )
        elif features.elapsed_pct >= 0.75:
            impact = cls.WEIGHT_SLA_CONSUMPTION
            raw_score += impact
            factors.append(
                ContributingFactor(
                    factor="SLA Consumption",
                    impact=impact,
                    explanation=f"{features.elapsed_pct * 100:.1f}% of the configured demo SLA has elapsed ({features.remaining_days:.1f} days remaining).",
                    source_data=f"elapsed_pct={features.elapsed_pct:.3f}, remaining_days={features.remaining_days:.1f}",
                )
            )

        # -------------------------------------------------------------------
        # 2. Document Completeness Factor
        # -------------------------------------------------------------------
        if features.missing_mandatory_docs > 0:
            impact = cls.WEIGHT_MISSING_DOCS
            raw_score += impact
            factors.append(
                ContributingFactor(
                    factor="Missing Mandatory Documents",
                    impact=impact,
                    explanation=f"{features.missing_mandatory_docs} required statutory checklist document(s) have not been uploaded.",
                    source_data=f"missing_mandatory_docs={features.missing_mandatory_docs}, total_checklist_items={features.total_checklist_items}",
                )
            )
        elif features.invalid_docs > 0:
            impact = 10
            raw_score += impact
            factors.append(
                ContributingFactor(
                    factor="Invalid Checklist Documents",
                    impact=impact,
                    explanation=f"{features.invalid_docs} document(s) failed deterministic compliance validation.",
                    source_data=f"invalid_docs={features.invalid_docs}",
                )
            )

        # -------------------------------------------------------------------
        # 3. Unresolved Query Factor
        # -------------------------------------------------------------------
        if features.has_unresolved_query:
            impact = cls.WEIGHT_UNRESOLVED_QUERY
            raw_score += impact
            delay_note = f" (pending for {features.days_in_query_state:.1f} days)" if features.days_in_query_state > 0 else ""
            factors.append(
                ContributingFactor(
                    factor="Unresolved Department Query",
                    impact=impact,
                    explanation=f"A clarification query raised by the department remains unaddressed by the applicant{delay_note}.",
                    source_data=f"has_unresolved_query=True, days_in_query_state={features.days_in_query_state:.1f}",
                )
            )

        # -------------------------------------------------------------------
        # 4. Inspection Pending Factor
        # -------------------------------------------------------------------
        if features.is_inspection_pending:
            impact = cls.WEIGHT_INSPECTION_PENDING
            raw_score += impact
            factors.append(
                ContributingFactor(
                    factor="Inspection Pending",
                    impact=impact,
                    explanation="Physical site and environmental safety inspection is pending completion.",
                    source_data="current_status=INSPECTION_PENDING",
                )
            )

        # -------------------------------------------------------------------
        # 5. Department Stage Delay Factor
        # -------------------------------------------------------------------
        if features.stage_delay_flag:
            impact = cls.WEIGHT_STAGE_DELAY
            raw_score += impact
            factors.append(
                ContributingFactor(
                    factor="Department Processing Delay",
                    impact=impact,
                    explanation=f"Application has remained in '{features.current_status}' for {features.days_in_current_stage:.1f} days without advancement.",
                    source_data=f"current_status={features.current_status}, days_in_current_stage={features.days_in_current_stage:.1f}",
                )
            )

        # Normalize score to 0 - 100
        normalized_score = min(max(raw_score, 0), 100)

        # Determine risk level
        if normalized_score >= cls.THRESHOLD_HIGH:
            risk_level = RiskLevel.HIGH
        elif normalized_score >= cls.THRESHOLD_MEDIUM:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW

        return normalized_score, risk_level, factors
