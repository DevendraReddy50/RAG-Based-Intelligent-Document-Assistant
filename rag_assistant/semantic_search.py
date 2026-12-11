"""Natural-language query search over the persistent Chroma vector store."""

from __future__ import annotations

import logging
import time

from .embeddings import EmbeddingModelError, embed_text
from .vector_store import (
    ChromaVectorStore,
    SearchResult,
    VectorStoreError,
    VectorStoreInputError,
)

logger = logging.getLogger(__name__)


class SemanticSearchInputError(ValueError):
    """Raised when a search query or result limit is invalid."""


class SemanticSearchError(RuntimeError):
    """Raised when query embedding or vector retrieval fails."""


class SemanticSearch:
    """Embed natural-language queries and search an existing Chroma collection."""

    def __init__(self, vector_store: ChromaVectorStore) -> None:
        if not hasattr(vector_store, "search"):
            raise SemanticSearchInputError("vector_store must provide a search method")
        self.vector_store = vector_store

    def search(
        self, query: str, top_k: int = 5, where: dict | None = None
    ) -> list[SearchResult]:
        """Return the nearest stored chunks for a natural-language query.

        Query vectors are produced by the existing embedding model. Stored
        document vectors are never regenerated during this operation.
        """
        if not isinstance(query, str):
            raise SemanticSearchInputError("query must be a string")
        if not query.strip():
            raise SemanticSearchInputError("query must not be empty")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
            raise SemanticSearchInputError("top_k must be a positive integer")

        embedding_started = time.perf_counter()
        try:
            query_embedding = embed_text(query)
            logger.info(
                "Query embedding completed: elapsed_ms=%.2f",
                (time.perf_counter() - embedding_started) * 1000,
            )
        except EmbeddingModelError as exc:
            raise SemanticSearchError(f"Could not embed the search query: {exc}") from exc
        except Exception as exc:
            raise SemanticSearchError(f"Query embedding failed: {exc}") from exc

        search_started = time.perf_counter()
        try:
            if where:
                results = self.vector_store.search(query_embedding, top_k=top_k, where=where)
            else:
                results = self.vector_store.search(query_embedding, top_k=top_k)
            logger.info(
                "Vector retrieval completed: top_k=%d result_count=%d elapsed_ms=%.2f",
                top_k,
                len(results),
                (time.perf_counter() - search_started) * 1000,
            )
            return results
        except VectorStoreInputError as exc:
            raise SemanticSearchInputError(f"Invalid query embedding: {exc}") from exc
        except VectorStoreError as exc:
            raise SemanticSearchError(f"Could not search the vector database: {exc}") from exc
        except Exception as exc:
            raise SemanticSearchError(f"Vector database search failed: {exc}") from exc
