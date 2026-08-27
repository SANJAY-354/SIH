import io
import logging
from typing import Any, Dict, List, Optional
import fitz  # PyMuPDF
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class DocumentPageContent(BaseModel):
    page_number: int
    text: str
    image_count: int
    rect: List[float] = Field(default_factory=list)


class ParsedDocument(BaseModel):
    filename: str
    total_pages: int
    metadata: Dict[str, Any] = Field(default_factory=dict)
    pages: List[DocumentPageContent] = Field(default_factory=list)
    full_text: str = ""


class PDFDocumentParser:
    """PDF parser utility powered by PyMuPDF (fitz)."""

    @classmethod
    def parse_bytes(cls, file_bytes: bytes, filename: str = "document.pdf") -> ParsedDocument:
        """Parse raw PDF byte stream and extract text & metadata."""
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        pages: List[DocumentPageContent] = []
        full_text_list: List[str] = []

        try:
            for page_idx in range(len(doc)):
                page = doc[page_idx]
                page_text = page.get_text("text")
                images = page.get_images()

                pages.append(
                    DocumentPageContent(
                        page_number=page_idx + 1,
                        text=page_text.strip(),
                        image_count=len(images),
                        rect=list(page.rect),
                    )
                )
                full_text_list.append(page_text.strip())

            metadata = dict(doc.metadata) if doc.metadata else {}

            return ParsedDocument(
                filename=filename,
                total_pages=len(doc),
                metadata=metadata,
                pages=pages,
                full_text="\n\n".join(full_text_list),
            )
        finally:
            doc.close()

    @classmethod
    def parse_file(cls, file_path: str) -> ParsedDocument:
        """Parse PDF directly from filesystem path."""
        with open(file_path, "rb") as f:
            return cls.parse_bytes(f.read(), filename=file_path)
