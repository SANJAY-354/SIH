from datetime import datetime, timezone
import logging
import re
from typing import List, Optional, Tuple
from app.domains.approvals.models import Approval
from app.domains.businesses.models import Business, BusinessProfile
from app.domains.checklists.models import ChecklistItem
from app.domains.documents.schemas import (
    DocumentValidationStatus,
    ExtractedMetadata,
    ValidationCheckItem,
)

logger = logging.getLogger(__name__)


class DeterministicDocumentValidator:
    """Deterministic Validation Engine for Statutory Compliance Documents.

    Executes 5 strict verification checks against the business profile and checklist requirements.
    Zero hallucination / non-LLM final decision making.
    """

    @classmethod
    def validate_document(
        cls,
        metadata: ExtractedMetadata,
        raw_text: str,
        business: Business,
        profile: Optional[BusinessProfile],
        checklist_item: Optional[ChecklistItem],
        approval: Optional[Approval],
    ) -> Tuple[DocumentValidationStatus, float, List[ValidationCheckItem], List[str]]:
        checks: List[ValidationCheckItem] = []
        failure_reasons: List[str] = []

        # -------------------------------------------------------------
        # CHECK 1: Document Type Matches Checklist Requirement
        # -------------------------------------------------------------
        if checklist_item:
            req_name = checklist_item.requirement_name.lower().strip()
            doc_type = (metadata.document_type or "").lower().strip()
            text_lower = raw_text.lower()

            # Normalize keywords
            req_tokens = set(re.findall(r"\b[a-zA-Z]{3,}\b", req_name))
            # Remove generic stop words
            req_tokens = {t for t in req_tokens if t not in ("and", "the", "for", "with", "form", "report", "plan")}

            matched_tokens = [t for t in req_tokens if t in doc_type or t in text_lower]
            token_match_ratio = len(matched_tokens) / len(req_tokens) if req_tokens else 1.0

            if token_match_ratio >= 0.5 or doc_type == req_name:
                checks.append(
                    ValidationCheckItem(
                        check_name="Document Type Match",
                        passed=True,
                        reason=f"Document type '{metadata.document_type}' matches requirement '{checklist_item.requirement_name}'.",
                        severity="INFO",
                    )
                )
            else:
                checks.append(
                    ValidationCheckItem(
                        check_name="Document Type Match",
                        passed=False,
                        reason=f"Document content does not match expected requirement '{checklist_item.requirement_name}'.",
                        severity="ERROR",
                    )
                )
                failure_reasons.append("Document type does not match the checklist requirement.")
        else:
            checks.append(
                ValidationCheckItem(
                    check_name="Document Type Match",
                    passed=True,
                    reason="No specific checklist requirement linked (standalone document).",
                    severity="INFO",
                )
            )

        # -------------------------------------------------------------
        # CHECK 2: Organization Name Matches Registered Business
        # -------------------------------------------------------------
        biz_name = (business.name or "").lower().strip()
        legal_name = (business.legal_name or "").lower().strip()
        extracted_org = (metadata.organization_name or "").lower().strip()

        # Clean noise words (pvt, ltd, private, limited)
        def clean_name(n: str) -> str:
            return re.sub(r"\b(pvt|ltd|private|limited|co|company|corp|inc)\b", "", n).replace(".", "").strip()

        clean_biz = clean_name(biz_name)
        clean_legal = clean_name(legal_name)
        clean_extracted = clean_name(extracted_org)

        if not extracted_org:
            checks.append(
                ValidationCheckItem(
                    check_name="Organization Name Match",
                    passed=False,
                    reason="Organization name could not be extracted from the document.",
                    severity="WARNING",
                )
            )
            failure_reasons.append("Organization name missing in document.")
        elif (
            clean_biz in clean_extracted
            or clean_extracted in clean_biz
            or (clean_legal and (clean_legal in clean_extracted or clean_extracted in clean_legal))
        ):
            checks.append(
                ValidationCheckItem(
                    check_name="Organization Name Match",
                    passed=True,
                    reason=f"Extracted organization '{metadata.organization_name}' matches business '{business.name}'.",
                    severity="INFO",
                )
            )
        else:
            checks.append(
                ValidationCheckItem(
                    check_name="Organization Name Match",
                    passed=False,
                    reason=f"Extracted organization '{metadata.organization_name}' does not match registered business '{business.name}'.",
                    severity="ERROR",
                )
            )
            failure_reasons.append(
                f"Organization mismatch: Document issued to '{metadata.organization_name}', expected '{business.name}'."
            )

        # -------------------------------------------------------------
        # CHECK 3: Required Fields Presence
        # -------------------------------------------------------------
        missing_fields = []
        if not metadata.document_type:
            missing_fields.append("document_type")
        if not metadata.document_number:
            missing_fields.append("document_number")

        if not missing_fields:
            checks.append(
                ValidationCheckItem(
                    check_name="Required Fields Presence",
                    passed=True,
                    reason="All primary statutory fields (document type, reference number, organization) extracted successfully.",
                    severity="INFO",
                )
            )
        else:
            checks.append(
                ValidationCheckItem(
                    check_name="Required Fields Presence",
                    passed=False,
                    reason=f"Missing non-critical statutory metadata fields: {', '.join(missing_fields)}.",
                    severity="WARNING",
                )
            )

        # -------------------------------------------------------------
        # CHECK 4: Expiry Date Validity (where applicable)
        # -------------------------------------------------------------
        if metadata.expiry_date:
            try:
                # Attempt date parsing
                exp_clean = metadata.expiry_date.replace("/", "-")
                # Try common formats
                parsed_exp = None
                for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m-%d-%Y", "%d-%m-%y"):
                    try:
                        parsed_exp = datetime.strptime(exp_clean, fmt).replace(tzinfo=timezone.utc)
                        break
                    except ValueError:
                        continue

                if parsed_exp:
                    now = datetime.now(timezone.utc)
                    if parsed_exp >= now:
                        checks.append(
                            ValidationCheckItem(
                                check_name="Expiry Date Validity",
                                passed=True,
                                reason=f"Document is within validity period (expires: {parsed_exp.strftime('%Y-%m-%d')}).",
                                severity="INFO",
                            )
                        )
                    else:
                        checks.append(
                            ValidationCheckItem(
                                check_name="Expiry Date Validity",
                                passed=False,
                                reason=f"Document expired on {parsed_exp.strftime('%Y-%m-%d')}.",
                                severity="ERROR",
                            )
                        )
                        failure_reasons.append(f"Document has expired (expiry date: {metadata.expiry_date}).")
                else:
                    checks.append(
                        ValidationCheckItem(
                            check_name="Expiry Date Validity",
                            passed=True,
                            reason=f"Expiry date specified as text '{metadata.expiry_date}'.",
                            severity="INFO",
                        )
                    )
            except Exception as e:
                checks.append(
                    ValidationCheckItem(
                        check_name="Expiry Date Validity",
                        passed=True,
                        reason=f"Expiry date present: {metadata.expiry_date}.",
                        severity="INFO",
                    )
                )
        else:
            checks.append(
                ValidationCheckItem(
                    check_name="Expiry Date Validity",
                    passed=True,
                    reason="Document does not require or specify an expiration date (perpetual / initial approval document).",
                    severity="INFO",
                )
            )

        # -------------------------------------------------------------
        # CHECK 5: Relevance to Selected Approval Requirement
        # -------------------------------------------------------------
        if approval:
            appr_name = approval.name.lower()
            auth_name = approval.authority.name.lower() if approval.authority else ""
            auth_code = approval.authority.code.lower() if approval.authority else ""

            text_lower = raw_text.lower()
            extracted_auth = (metadata.issuing_authority or "").lower()

            is_relevant = (
                auth_code in text_lower
                or (auth_name and auth_name in text_lower)
                or (extracted_auth and (extracted_auth in auth_name or auth_name in extracted_auth))
                or any(w in text_lower for w in re.findall(r"\b[a-zA-Z]{4,}\b", appr_name))
            )

            if is_relevant:
                checks.append(
                    ValidationCheckItem(
                        check_name="Approval Requirement Relevance",
                        passed=True,
                        reason=f"Document content and statutory authority align with approval '{approval.name}'.",
                        severity="INFO",
                    )
                )
            else:
                checks.append(
                    ValidationCheckItem(
                        check_name="Approval Requirement Relevance",
                        passed=False,
                        reason=f"Document authority/substance does not appear related to approval '{approval.name}'.",
                        severity="WARNING",
                    )
                )
        else:
            checks.append(
                ValidationCheckItem(
                    check_name="Approval Requirement Relevance",
                    passed=True,
                    reason="No statutory approval constraint linked.",
                    severity="INFO",
                )
            )

        # -------------------------------------------------------------
        # FINAL STATUS & SCORE AGGREGATION
        # -------------------------------------------------------------
        passed_checks = sum(1 for c in checks if c.passed)
        total_checks = len(checks)
        score = round(passed_checks / total_checks, 2) if total_checks else 1.0

        has_critical_error = any(c.severity == "ERROR" and not c.passed for c in checks)
        has_warning = any(c.severity == "WARNING" and not c.passed for c in checks)

        if has_critical_error:
            status = DocumentValidationStatus.INVALID
        elif has_warning or score < 0.8:
            status = DocumentValidationStatus.NEEDS_REVIEW
        else:
            status = DocumentValidationStatus.VALID

        return status, score, checks, failure_reasons
