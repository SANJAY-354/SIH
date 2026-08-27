import pytest
import fitz
from app.documents.ocr import MockOCREngine, OCREngineFactory
from app.documents.parser import PDFDocumentParser


def test_pdf_document_parser_mock():
    # Create a small valid PDF in memory
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Industrial Safety Audit Report\nFacility: Plant Alpha")
    pdf_bytes = doc.tobytes()
    doc.close()

    parsed = PDFDocumentParser.parse_bytes(pdf_bytes, filename="test_audit.pdf")
    assert parsed.total_pages == 1
    assert "Industrial Safety Audit Report" in parsed.full_text
    assert parsed.pages[0].page_number == 1


@pytest.mark.asyncio
async def test_ocr_engine_mock():
    engine = OCREngineFactory.get_engine("mock")
    assert isinstance(engine, MockOCREngine)

    dummy_image_bytes = b"fake-image-data"
    result = await engine.extract_text_from_image(dummy_image_bytes)
    assert result.confidence > 0.9
    assert "APPROVED" in result.full_text
    assert len(result.words) > 0
