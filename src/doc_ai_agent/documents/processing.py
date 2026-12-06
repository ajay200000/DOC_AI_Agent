from __future__ import annotations

import io
import re
import uuid
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".csv"}


class InvalidDocument(ValueError):
    """Raised when an uploaded file cannot be safely extracted."""


def extract_text(filename: str, payload: bytes) -> tuple[str, str]:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise InvalidDocument(f"Unsupported file type. Use: {supported}.")

    if extension == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(payload))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except (PdfReadError, ValueError, OSError) as exc:
            raise InvalidDocument("This PDF could not be read.") from exc
        content_type = "application/pdf"
    else:
        try:
            text = payload.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise InvalidDocument("Text documents must be UTF-8 encoded.") from exc
        content_type = {
            ".txt": "text/plain",
            ".md": "text/markdown",
            ".csv": "text/csv",
        }[extension]

    text = text.strip()
    if not text:
        raise InvalidDocument(
            "No extractable text was found. Scanned PDFs need OCR before upload."
        )
    return text, content_type


def chunk_text(text: str, size: int, overlap: int) -> list[tuple[int, str]]:
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("Chunk overlap must be non-negative and smaller than chunk size.")

    chunks: list[tuple[int, str]] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start + size // 2:
                end = boundary
        content = text[start:end].strip()
        if content:
            chunks.append((len(chunks), content))
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def new_id() -> str:
    return str(uuid.uuid4())


def lexical_query(text: str) -> str:
    terms = re.findall(r"[\w]+", text, flags=re.UNICODE)
    return " OR ".join(f'"{term}"' for term in terms)
