from abc import ABC, abstractmethod
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.core.config import settings

logger = logging.getLogger(__name__)


class OCRBoundingBox(BaseModel):
    x: float
    y: float
    width: float
    height: float


class OCRWord(BaseModel):
    text: str
    confidence: float
    bounding_box: Optional[OCRBoundingBox] = None


class OCRResult(BaseModel):
    full_text: str
    confidence: float
    words: List[OCRWord] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BaseOCREngine(ABC):
    """Abstract base class for pluggable OCR engines."""

    @abstractmethod
    async def extract_text_from_image(self, image_bytes: bytes) -> OCRResult:
        """Extract text from an image byte stream."""
        pass


class MockOCREngine(BaseOCREngine):
    """Mock OCR engine for testing, development, and offline environments."""

    async def extract_text_from_image(self, image_bytes: bytes) -> OCRResult:
        logger.info("Running MockOCREngine on image bytes (%d bytes)", len(image_bytes))
        sample_text = "INDUSTRIAL COMPLIANCE & SAFETY APPROVAL CERTIFICATE\nStatus: APPROVED"
        return OCRResult(
            full_text=sample_text,
            confidence=0.99,
            words=[
                OCRWord(text=w, confidence=0.99)
                for w in sample_text.split()
            ],
            metadata={"engine": "mock"},
        )


class TesseractOCREngine(BaseOCREngine):
    """Tesseract OCR engine implementation (using pytesseract when available)."""

    def __init__(self) -> None:
        self._available = False
        try:
            import pytesseract  # type: ignore
            self._available = True
        except ImportError:
            logger.info("pytesseract is not installed; falling back to mock mode if called.")

    async def extract_text_from_image(self, image_bytes: bytes) -> OCRResult:
        if not self._available:
            logger.warning("pytesseract not installed; using mock extraction.")
            return await MockOCREngine().extract_text_from_image(image_bytes)

        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore
        import io

        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
        return OCRResult(
            full_text=text.strip(),
            confidence=0.90,
            words=[OCRWord(text=w, confidence=0.90) for w in text.split()],
            metadata={"engine": "tesseract"},
        )


class OCREngineFactory:
    """Factory to create OCR engines based on configuration."""

    @staticmethod
    def get_engine(engine_type: Optional[str] = None) -> BaseOCREngine:
        engine = (engine_type or settings.OCR_ENGINE).lower()
        if engine == "tesseract":
            return TesseractOCREngine()
        elif engine == "mock":
            return MockOCREngine()
        else:
            logger.warning("Unknown OCR engine '%s', defaulting to MockOCREngine", engine)
            return MockOCREngine()
