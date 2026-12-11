"""Word-aware text chunking with optional PDF page metadata."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .pdf_loader import PDFPage


@dataclass(frozen=True)
class TextChunk:
    """A text chunk and the metadata needed to trace it to its source."""

    text: str
    metadata: dict[str, int]


def _validate_sizes(chunk_size: int, chunk_overlap: int) -> None:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")


def _split_one_page(
    text: str,
    *,
    chunk_size: int,
    chunk_overlap: int,
    first_chunk_index: int,
    page_number: int | None,
) -> list[TextChunk]:
    words = text.split()
    chunks: list[TextChunk] = []
    start = 0

    while start < len(words):
        end = start
        char_count = 0
        while end < len(words):
            added_length = len(words[end]) + (1 if end > start else 0)
            if end > start and char_count + added_length > chunk_size:
                break
            # A single long word is kept whole instead of being split.
            char_count += added_length
            end += 1

        chunk_text = " ".join(words[start:end])
        metadata = {"chunk_index": first_chunk_index + len(chunks)}
        if page_number is not None:
            metadata["page_number"] = page_number
        chunks.append(TextChunk(text=chunk_text, metadata=metadata))

        if end >= len(words):
            break

        # Carry complete trailing words into the next chunk, up to the requested
        # overlap budget. If no whole word fits, continue without overlap.
        next_start = end
        overlap_chars = 0
        while next_start > start:
            previous_word_length = len(words[next_start - 1])
            added_length = previous_word_length + (1 if overlap_chars else 0)
            if overlap_chars + added_length > chunk_overlap:
                break
            overlap_chars += added_length
            next_start -= 1
        start = next_start if next_start > start else end

    return chunks


def split_text(
    text: str,
    *,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    page_number: int | None = None,
) -> list[TextChunk]:
    """Split text into word-safe chunks with configurable size and overlap.

    Chunk size and overlap are measured in characters. Boundaries move to whole
    words, so an individual word longer than ``chunk_size`` remains intact.
    Empty or whitespace-only text returns an empty list.
    """
    _validate_sizes(chunk_size, chunk_overlap)
    if page_number is not None and page_number < 1:
        raise ValueError("page_number must be one-based (greater than zero)")
    if not text or not text.strip():
        return []
    return _split_one_page(
        text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        first_chunk_index=0,
        page_number=page_number,
    )


def split_pages(
    pages: Iterable[PDFPage],
    *,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[TextChunk]:
    """Chunk PDF pages independently, preserving each source page number."""
    _validate_sizes(chunk_size, chunk_overlap)
    chunks: list[TextChunk] = []
    for page in pages:
        if page.page_number < 1:
            raise ValueError("PDF page numbers must be one-based")
        if not page.text or not page.text.strip():
            continue
        page_chunks = _split_one_page(
            page.text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            first_chunk_index=len(chunks),
            page_number=page.page_number,
        )
        chunks.extend(page_chunks)
    return chunks
