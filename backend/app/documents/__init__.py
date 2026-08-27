"""Document processing and OCR package."""

from app.documents.ocr import (
    BaseOCREngine,
    MockOCREngine,
    OCREngineFactory,
    OCRResult,
    OCRWord,
    TesseractOCREngine,
)
from app.documents.parser import DocumentPageContent, PDFDocumentParser, ParsedDocument

__all__ = [
    "PDFDocumentParser",
    "ParsedDocument",
    "DocumentPageContent",
    "BaseOCREngine",
    "MockOCREngine",
    "TesseractOCREngine",
    "OCREngineFactory",
    "OCRResult",
    "OCRWord",
]
