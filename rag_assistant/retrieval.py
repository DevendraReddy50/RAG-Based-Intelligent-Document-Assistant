"""Prepare semantically retrieved chunks as grounded LLM context."""

from __future__ import annotations

from dataclasses import dataclass
import logging
import time
from typing import Any

from .semantic_search import (
    SemanticSearch,
    SemanticSearchError,
    SemanticSearchInputError,
)
from .vector_store import SearchResult

logger = logging.getLogger(__name__)


class RetrievalInputError(ValueError):
    """Raised when a user question or retrieval limit is invalid."""


class RetrievalError(RuntimeError):
    """Raised when semantic retrieval or context preparation fails."""


@dataclass(frozen=True)
class RetrievedChunk:
    """A retrieved text chunk with its source and ranking information."""

    chunk_id: str
    text: str
    document_name: str | None
    page_number: int | str | None
    metadata: dict[str, Any]
    similarity: float
    distance: float


@dataclass(frozen=True)
class RetrievalResult:
    """The question, structured matches, and formatted context for a later LLM."""

    question: str
    chunks: tuple[RetrievedChunk, ...]
    context: str


_SOURCE_KEYS = ("document_name", "source_name", "file_name", "filename", "source")


def _to_retrieved_chunk(result: SearchResult) -> RetrievedChunk:
    metadata = dict(result.metadata or {})
    document_name = next(
        (
            metadata[key]
            for key in _SOURCE_KEYS
            if isinstance(metadata.get(key), str) and metadata[key].strip()
        ),
        None,
    )
    page_number = metadata.get("page_number", metadata.get("page"))
    if isinstance(page_number, bool) or not isinstance(page_number, (int, str)):
        page_number = None
    return RetrievedChunk(
        chunk_id=result.id,
        text=result.text,
        document_name=document_name,
        page_number=page_number,
        metadata=metadata,
        similarity=result.similarity,
        distance=result.distance,
    )


def _format_context(chunks: tuple[RetrievedChunk, ...]) -> str:
    sections = []
    for index, chunk in enumerate(chunks, start=1):
        document = chunk.document_name or "not provided"
        page = chunk.page_number if chunk.page_number is not None else "not provided"
        sections.append(
            f"[Source {index}: {document}, page {page}]\n"
            f"{chunk.text}"
        )
    return "\n\n".join(sections)


class RetrievalPipeline:
    """Retrieve relevant chunks and format them as traceable LLM context.

    This stage stops before language-model generation. It delegates query
    embedding and Chroma search to the existing ``SemanticSearch`` component.
    """

    def __init__(self, semantic_search: SemanticSearch) -> None:
        if not hasattr(semantic_search, "search"):
            raise RetrievalInputError("semantic_search must provide a search method")
        self.semantic_search = semantic_search

    def retrieve(
        self, question: str, top_k: int = 5, where: dict | None = None
    ) -> RetrievalResult:
        """Return structured matches and a context string for ``question``."""
        if not isinstance(question, str):
            raise RetrievalInputError("question must be a string")
        if not question.strip():
            raise RetrievalInputError("question must not be empty")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
            raise RetrievalInputError("top_k must be a positive integer")

        retrieval_started = time.perf_counter()
        try:
            if where:
                results = self.semantic_search.search(question, top_k=top_k, where=where)
            else:
                results = self.semantic_search.search(question, top_k=top_k)
            context_started = time.perf_counter()
            chunks = tuple(_to_retrieved_chunk(result) for result in results)
            context = _format_context(chunks)
            logger.info(
                "Context preparation completed: chunks=%d chars=%d elapsed_ms=%.2f",
                len(chunks),
                len(context),
                (time.perf_counter() - context_started) * 1000,
            )
            logger.info(
                "Retrieval pipeline completed: top_k=%d elapsed_ms=%.2f",
                top_k,
                (time.perf_counter() - retrieval_started) * 1000,
            )
            return RetrievalResult(question=question, chunks=chunks, context=context)
        except SemanticSearchInputError as exc:
            raise RetrievalInputError(f"Invalid retrieval request: {exc}") from exc
        except SemanticSearchError as exc:
            raise RetrievalError(f"Could not retrieve document context: {exc}") from exc
        except RetrievalInputError:
            raise
        except Exception as exc:
            raise RetrievalError(f"Could not prepare retrieved context: {exc}") from exc
