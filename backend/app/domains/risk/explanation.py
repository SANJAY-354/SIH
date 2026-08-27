from typing import List
from app.domains.risk.features import RiskFeatureVector
from app.domains.risk.schemas import ContributingFactor, RiskLevel


class RiskExplanationEngine:
    """Generates actionable guidance and executive summaries based on active risk drivers."""

    @classmethod
    def generate_recommendations(
        cls, features: RiskFeatureVector, factors: List[ContributingFactor]
    ) -> List[str]:
        recommendations: List[str] = []

        if features.has_unresolved_query:
            recommendations.append("Submit formal clarification response and supporting annexures for the outstanding department query.")

        if features.missing_mandatory_docs > 0:
            recommendations.append(f"Upload the {features.missing_mandatory_docs} missing mandatory checklist document(s) to complete the verification dossier.")

        if features.invalid_docs > 0:
            recommendations.append("Review and re-upload documents that failed deterministic compliance validation.")

        if features.is_inspection_pending:
            recommendations.append("Coordinate with the assigned regional inspection officer to schedule and complete site verification.")

        if features.is_sla_breached:
            recommendations.append("Immediate escalation required: Statutory SLA turnaround time has been breached. Notify nodal authority officer.")
        elif features.elapsed_pct >= 0.75:
            recommendations.append("Flag application as urgent with department scrutiny cell to avoid imminent SLA breach.")

        if features.stage_delay_flag:
            recommendations.append("Request a status update from the department desk officer regarding prolonged review duration.")

        if not recommendations:
            recommendations.append("Application processing is healthy and on schedule. Continue standard statutory tracking.")

        return recommendations

    @classmethod
    def generate_narrative_summary(
        cls,
        features: RiskFeatureVector,
        risk_score: int,
        risk_level: RiskLevel,
        factors: List[ContributingFactor],
    ) -> str:
        if risk_level == RiskLevel.LOW:
            return (
                f"Application {features.application_number} is assessed as LOW risk (Score: {risk_score}/100). "
                f"Processing is proceeding normally with {features.remaining_days:.1f} days remaining in the SLA window."
            )
        elif risk_level == RiskLevel.MEDIUM:
            factor_names = ", ".join(f.factor for f in factors) or "approaching deadlines"
            return (
                f"Application {features.application_number} is assessed as MEDIUM risk (Score: {risk_score}/100). "
                f"Potential approval bottleneck detected due to: {factor_names}."
            )
        else:  # HIGH
            factor_names = ", ".join(f.factor for f in factors) or "critical delays"
            return (
                f"Application {features.application_number} is assessed as HIGH risk (Score: {risk_score}/100). "
                f"Significant delay risk requiring immediate mitigation across: {factor_names}."
            )
