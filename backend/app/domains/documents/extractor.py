import io
import json
import logging
import re
from typing import Any, Dict, Optional, Tuple
import fitz  # PyMuPDF
from app.ai.openai_client import openai_manager
from app.documents.ocr import OCREngineFactory
from app.documents.parser import PDFDocumentParser
from app.domains.documents.schemas import ExtractedMetadata

logger = logging.getLogger(__name__)


class DocumentTextExtractor:
    """Extracts raw text from PDF files and images with automatic OCR fallback."""

    @classmethod
    async def extract_text(
        cls, file_bytes: bytes, filename: str, mime_type: str
    ) -> Tuple[str, bool]:
        """Extract text from bytes. Returns (extracted_text, ocr_applied)."""
        ocr_applied = False
        full_text = ""

        is_pdf = filename.lower().endswith(".pdf") or "pdf" in mime_type.lower()
        is_image = any(
            filename.lower().endswith(ext)
            for ext in (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp")
        ) or "image" in mime_type.lower()

        if is_pdf:
            try:
                parsed_pdf = PDFDocumentParser.parse_bytes(file_bytes, filename=filename)
                full_text = parsed_pdf.full_text.strip()
            except Exception as e:
                logger.warning("PyMuPDF parser encountered error on %s: %s", filename, e)

            # If PDF has minimal or no text layer (scanned document), run OCR on rendered pages
            if len(full_text) < 50:
                logger.info("PDF has insufficient text layer (%d chars). Triggering OCR fallback.", len(full_text))
                ocr_engine = OCREngineFactory.get_engine()
                ocr_texts = []
                try:
                    doc = fitz.open(stream=file_bytes, filetype="pdf")
                    for page_idx in range(min(len(doc), 5)):  # Process up to first 5 pages
                        page = doc[page_idx]
                        pix = page.get_pixmap()
                        img_bytes = pix.tobytes("png")
                        ocr_res = await ocr_engine.extract_text_from_image(img_bytes)
                        if ocr_res.full_text:
                            ocr_texts.append(ocr_res.full_text)
                    doc.close()
                    full_text = "\n\n".join(ocr_texts).strip()
                    ocr_applied = True
                except Exception as exc:
                    logger.warning("OCR fallback on PDF failed: %s", exc)

        elif is_image:
            ocr_engine = OCREngineFactory.get_engine()
            ocr_res = await ocr_engine.extract_text_from_image(file_bytes)
            full_text = ocr_res.full_text.strip()
            ocr_applied = True

        else:
            # Try decoding as plain text
            try:
                full_text = file_bytes.decode("utf-8", errors="ignore").strip()
            except Exception:
                full_text = ""

        return full_text, ocr_applied


class DocumentFieldExtractor:
    """Extracts structured statutory compliance fields from extracted text."""

    @classmethod
    async def extract_fields(cls, text: str, filename: str) -> ExtractedMetadata:
        """Extracts document_type, organization_name, document_number, issuing_authority, issue_date, expiry_date."""
        if not text.strip():
            return ExtractedMetadata(
                document_type="Unknown Document",
                raw_confidence=0.0,
            )

        # 1. Deterministic heuristic extraction
        metadata = cls._heuristic_extraction(text, filename)

        # 2. If OpenAI is configured, refine extraction asynchronously
        if openai_manager.is_configured:
            try:
                ai_meta = await cls._ai_extraction(text)
                if ai_meta:
                    return ai_meta
            except Exception as exc:
                logger.warning("AI-assisted extraction failed, using heuristic result: %s", exc)

        return metadata

    @classmethod
    def _heuristic_extraction(cls, text: str, filename: str) -> ExtractedMetadata:
        lines = [line.strip() for line in text.splitlines() if line.strip()]

        # 1. Organization Name Extraction
        org_name = None
        org_patterns = [
            r"(?:Company|Enterprise|Facility|Applicant|Issued To|Name of Unit|Industry)\s*[:\-–]\s*([A-Za-z0-9\s,\.\(\)&'\-]+?)(?:\n|$|\. )",
            r"M/s\.?\s+([A-Za-z0-9\s,\.\(\)&'\-]+?)(?:\s+has|\s+is|\s+hereby|\n|\.|$)",
            r"M/s\.?\s+([A-Za-z0-9\s,\.\(\)&'\-]+?(?:Pvt|Private|Ltd|Limited|LLP|Corporation|Enterprises)[A-Za-z0-9\s]*)",
        ]
        for pattern in org_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted = match.group(1).strip()
                if len(extracted) > 3 and len(extracted) < 150:
                    org_name = extracted
                    break

        # 2. Document Number / Reference Number
        doc_num = None
        num_patterns = [
            r"(?:Document No|Certificate No|EC File No|File No|Reference No|Ref No|Permit No|Registration No|Application No|Order No)\s*[:\-–]\s*([A-Za-z0-9\/\-_]+)",
            r"No\.\s*([A-Za-z0-9\/\-_]{6,30})",
        ]
        for pattern in num_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                doc_num = match.group(1).strip()
                break

        # 3. Document Type Classification
        doc_type = "Statutory Compliance Document"
        lower_text = text.lower()
        if "environment impact assessment" in lower_text or "eia report" in lower_text:
            doc_type = "Comprehensive Environment Impact Assessment (EIA) Report"
        elif "consent to establish" in lower_text or "cte application" in lower_text or "water & air acts" in lower_text:
            doc_type = "Consent to Establish (CTE) - Water & Air Acts"
        elif "hazardous waste" in lower_text:
            doc_type = "Hazardous Waste Management Authorization (Form 1)"
        elif "disaster management plan" in lower_text or "dmp" in lower_text or "risk assessment" in lower_text:
            doc_type = "Risk Assessment & Disaster Management Plan (DMP)"
        elif "fire" in lower_text and ("noc" in lower_text or "certificate" in lower_text):
            doc_type = "Fire & Safety No Objection Certificate (TNFRS)"
        elif "peso" in lower_text or "pressure vessel" in lower_text:
            doc_type = "PESO Hazardous Chemical & Pressure Vessel Storage License"
        elif "factory plan" in lower_text or "factories act" in lower_text or "dish" in lower_text:
            doc_type = "Factory Plan Approval & Safety Clearance (DISH)"

        # 4. Issuing Authority
        authority = None
        if "moefcc" in lower_text or "ministry of environment" in lower_text or "seiaa" in lower_text:
            authority = "Ministry of Environment, Forest and Climate Change (MoEFCC)"
        elif "tnpcb" in lower_text or "tamil nadu pollution control board" in lower_text:
            authority = "Tamil Nadu Pollution Control Board (TNPCB)"
        elif "peso" in lower_text or "petroleum and explosives" in lower_text:
            authority = "Petroleum and Explosives Safety Organization (PESO)"
        elif "fire and rescue" in lower_text or "tnfrs" in lower_text:
            authority = "Tamil Nadu Fire and Rescue Services Department"
        elif "dish" in lower_text or "directorate of industrial safety" in lower_text or "factories" in lower_text:
            authority = "Directorate of Industrial Safety and Health (DISH - TN)"

        # 5. Issue Date & Expiry Date Extraction
        issue_date = None
        expiry_date = None

        issue_date_match = re.search(
            r"(?:Date of Issue|Issued on|Date|Dated)\s*[:\-–]\s*([0-9]{4}[-/][0-9]{2}[-/][0-9]{2}|[0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4}|[0-9]{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+[0-9]{4})",
            text,
            re.IGNORECASE,
        )
        if issue_date_match:
            issue_date = issue_date_match.group(1).strip()

        expiry_date_match = re.search(
            r"(?:Valid Till|Valid Upto|Expiry Date|Expires on|Validity)\s*[:\-–]\s*([0-9]{4}[-/][0-9]{2}[-/][0-9]{2}|[0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4}|[0-9]{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+[0-9]{4})",
            text,
            re.IGNORECASE,
        )
        if expiry_date_match:
            expiry_date = expiry_date_match.group(1).strip()

        return ExtractedMetadata(
            document_type=doc_type,
            organization_name=org_name,
            document_number=doc_num,
            issuing_authority=authority,
            issue_date=issue_date,
            expiry_date=expiry_date,
            raw_confidence=0.95 if (org_name or doc_num) else 0.70,
        )

    @classmethod
    async def _ai_extraction(cls, text: str) -> Optional[ExtractedMetadata]:
        client = openai_manager.get_client()
        prompt = (
            "You are a regulatory document parser. Extract the following fields from the compliance document text:\n"
            "- document_type: str\n"
            "- organization_name: str\n"
            "- document_number: str\n"
            "- issuing_authority: str\n"
            "- issue_date: str (YYYY-MM-DD if possible)\n"
            "- expiry_date: str (YYYY-MM-DD if possible or null)\n"
            "Return valid JSON matching this schema strictly."
        )
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": text[:4000]},
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
        )
        content = response.choices[0].message.content
        if content:
            parsed = json.loads(content)
            return ExtractedMetadata(**parsed, raw_confidence=0.98)
        return None
