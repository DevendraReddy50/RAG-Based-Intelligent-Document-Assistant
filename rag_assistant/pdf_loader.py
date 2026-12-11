"""PDF text extraction helpers for the local RAG assistant."""

from __future__ import annotations

import io
import os
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from pypdf import PdfReader


class PDFExtractionError(ValueError):
    """Raised when a PDF cannot provide extractable text."""


@dataclass(frozen=True)
class PDFPage:
    """Text extracted from one PDF page, using a one-based page number."""

    page_number: int
    text: str


def extract_pdf_pages(
    source: str | os.PathLike[str] | bytes | bytearray | BinaryIO,
) -> list[PDFPage]:
    """Extract text page by page from a path, bytes, or seekable binary stream.

    Empty pages are retained so page numbers remain aligned with the source PDF.
    The caller retains ownership of file-like inputs, whose original position is
    restored after extraction.
    """
    stream: BinaryIO | io.BytesIO
    owns_stream = False
    original_position: int | None = None

    try:
        if isinstance(source, (bytes, bytearray)):
            stream = io.BytesIO(source)
            owns_stream = True
        elif isinstance(source, (str, os.PathLike)):
            stream = Path(source).open("rb")
            owns_stream = True
        elif hasattr(source, "read") and hasattr(source, "seek"):
            stream = source
            try:
                original_position = stream.tell()
            except (OSError, AttributeError):
                original_position = None
        else:
            raise PDFExtractionError(
                "Provide a PDF path, PDF bytes, or a seekable binary file."
            )

        stream.seek(0)
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted:
            try:
                decrypted = reader.decrypt("")
            except Exception as exc:
                raise PDFExtractionError(
                    "This PDF is encrypted and cannot be opened without a password."
                ) from exc
            if not decrypted:
                raise PDFExtractionError(
                    "This PDF is encrypted and cannot be opened without a password."
                )

        pages = [
            PDFPage(page_number=index, text=(page.extract_text() or "").strip())
            for index, page in enumerate(reader.pages, start=1)
        ]
        if not any(page.text for page in pages):
            raise PDFExtractionError(
                "This PDF contains no extractable text. It may be scanned or image-only."
            )
        return pages
    except PDFExtractionError:
        raise
    except Exception as exc:
        raise PDFExtractionError(f"Could not read PDF text: {exc}") from exc
    finally:
        if "stream" in locals():
            if owns_stream:
                stream.close()
            elif original_position is not None:
                try:
                    stream.seek(original_position)
                except (OSError, AttributeError):
                    pass


def extract_pdf_text(source: str | os.PathLike[str] | bytes | bytearray | BinaryIO) -> str:
    """Extract PDF text into one string, separating pages with a blank line."""
    pages = extract_pdf_pages(source)
    return "\n\n".join(page.text for page in pages if page.text).strip()
