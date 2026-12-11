"""Persistent ChromaDB storage for text chunks and supplied embeddings."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
from typing import Iterable, Sequence
from uuid import uuid4

import chromadb
import numpy as np

from .text_splitter import TextChunk

EMBEDDING_DIMENSION = 384
DEFAULT_COLLECTION_NAME = "rag_document_chunks"
DEFAULT_PERSIST_DIRECTORY = Path(__file__).resolve().parents[1] / "vectorstore"


class VectorStoreError(RuntimeError):
    """Raised when ChromaDB cannot complete a storage operation."""


class VectorStoreInputError(ValueError):
    """Raised when chunks, IDs, metadata, or embeddings are invalid."""


class DuplicateIDError(VectorStoreInputError):
    """Raised when an ID is duplicated in the request or collection."""


@dataclass(frozen=True)
class StoredChunk:
    """A stored chunk, including the vector used for retrieval."""

    id: str
    text: str
    embedding: np.ndarray
    metadata: dict[str, str | int | float | bool]


@dataclass(frozen=True)
class SearchResult:
    """A chunk returned by similarity search; lower distance is more similar."""

    id: str
    text: str
    metadata: dict[str, str | int | float | bool]
    distance: float
    similarity: float


class ChromaVectorStore:
    """Store and search text chunks in a local persistent Chroma collection.

    This class stores caller-supplied embeddings as-is. It does not create or
    download embeddings; callers can pass vectors from ``embeddings.py``.
    """

    def __init__(
        self,
        persist_directory: str | Path = DEFAULT_PERSIST_DIRECTORY,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        embedding_dimension: int = EMBEDDING_DIMENSION,
    ) -> None:
        if not isinstance(collection_name, str) or not collection_name.strip():
            raise VectorStoreInputError("collection_name must be a non-empty string")
        if not isinstance(embedding_dimension, int) or embedding_dimension <= 0:
            raise VectorStoreInputError("embedding_dimension must be a positive integer")

        self.persist_directory = Path(persist_directory)
        self.collection_name = collection_name
        self.embedding_dimension = embedding_dimension
        try:
            self._client = chromadb.PersistentClient(path=str(self.persist_directory))
            self._collection = self._client.get_or_create_collection(
                name=collection_name,
                embedding_function=None,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as exc:
            raise VectorStoreError(
                f"Could not open Chroma database at {self.persist_directory}: {exc}"
            ) from exc

    @staticmethod
    def _metadata_for_chroma(metadata: dict) -> dict[str, str | int | float | bool]:
        if not isinstance(metadata, dict):
            raise VectorStoreInputError("Chunk metadata must be a dictionary")
        cleaned: dict[str, str | int | float | bool] = {}
        for key, value in metadata.items():
            if not isinstance(key, str) or not key.strip():
                raise VectorStoreInputError("Metadata keys must be non-empty strings")
            if isinstance(value, np.generic):
                value = value.item()
            if isinstance(value, float) and not math.isfinite(value):
                raise VectorStoreInputError(f"Metadata value for {key!r} must be finite")
            if not isinstance(value, (str, int, float, bool)):
                raise VectorStoreInputError(
                    f"Metadata value for {key!r} must be a string, number, or boolean"
                )
            cleaned[key] = value
        return cleaned

    def _embedding_matrix(self, embeddings: object, expected_rows: int) -> np.ndarray:
        try:
            matrix = np.asarray(embeddings, dtype=np.float32)
        except (TypeError, ValueError) as exc:
            raise VectorStoreInputError("Embeddings must be numeric vectors") from exc
        expected_shape = (expected_rows, self.embedding_dimension)
        if matrix.shape != expected_shape:
            raise VectorStoreInputError(
                f"Embedding shape must be {expected_shape}; received {matrix.shape}"
            )
        if not np.isfinite(matrix).all():
            raise VectorStoreInputError("Embeddings must contain only finite values")
        if expected_rows and np.any(np.linalg.norm(matrix, axis=1) == 0):
            raise VectorStoreInputError("Embedding vectors must not be all zeros")
        return matrix

    def add_chunks(
        self,
        chunks: Iterable[TextChunk],
        embeddings: object,
        ids: Sequence[str] | None = None,
    ) -> list[str]:
        """Add chunks and their already-computed vectors; return their IDs."""
        try:
            chunk_list = list(chunks)
        except TypeError as exc:
            raise VectorStoreInputError("chunks must be an iterable of TextChunk values") from exc

        if not chunk_list:
            if ids:
                raise VectorStoreInputError("IDs were supplied but there are no chunks")
            self._embedding_matrix(embeddings, expected_rows=0)
            return []
        if any(not isinstance(chunk, TextChunk) for chunk in chunk_list):
            raise VectorStoreInputError("Every item must be a TextChunk")
        if any(not isinstance(chunk.text, str) or not chunk.text.strip() for chunk in chunk_list):
            raise VectorStoreInputError("Chunk text must not be empty")

        matrix = self._embedding_matrix(embeddings, expected_rows=len(chunk_list))
        if ids is None:
            chunk_ids = [str(uuid4()) for _ in chunk_list]
        else:
            if isinstance(ids, (str, bytes)):
                raise VectorStoreInputError("IDs must be a sequence of unique strings")
            chunk_ids = list(ids)
            if len(chunk_ids) != len(chunk_list):
                raise VectorStoreInputError("The number of IDs must match the number of chunks")
            if any(not isinstance(item, str) or not item.strip() for item in chunk_ids):
                raise VectorStoreInputError("Every ID must be a non-empty string")

        if len(set(chunk_ids)) != len(chunk_ids):
            raise DuplicateIDError("Duplicate IDs were supplied in one add request")

        metadatas = [self._metadata_for_chroma(chunk.metadata) for chunk in chunk_list]
        try:
            existing = self._collection.get(ids=chunk_ids, include=["metadatas"])
            existing_ids = set(existing["ids"])
            duplicates = existing_ids.intersection(chunk_ids)
            if duplicates:
                duplicate_list = ", ".join(sorted(duplicates))
                raise DuplicateIDError(
                    f"These IDs already exist in the collection: {duplicate_list}"
                )
            # Supplying embeddings directly prevents Chroma from embedding text again.
            self._collection.add(
                ids=chunk_ids,
                documents=[chunk.text for chunk in chunk_list],
                embeddings=matrix.tolist(),
                metadatas=metadatas,
            )
            return chunk_ids
        except DuplicateIDError:
            raise
        except Exception as exc:
            raise VectorStoreError(f"Could not add chunks to Chroma: {exc}") from exc

    def get_chunks(self, ids: Sequence[str] | None = None) -> list[StoredChunk]:
        """Retrieve stored text, embeddings, and metadata, optionally by ID."""
        if ids is not None:
            if isinstance(ids, (str, bytes)):
                raise VectorStoreInputError("ids must be a sequence of strings")
            ids = list(ids)
            if not ids:
                return []
            if any(not isinstance(item, str) or not item.strip() for item in ids):
                raise VectorStoreInputError("Every ID must be a non-empty string")
        try:
            result = self._collection.get(
                ids=ids,
                include=["documents", "embeddings", "metadatas"],
            )
            records = []
            for index, chunk_id in enumerate(result["ids"]):
                records.append(
                    StoredChunk(
                        id=chunk_id,
                        text=result["documents"][index],
                        embedding=np.asarray(result["embeddings"][index], dtype=np.float32),
                        metadata=result["metadatas"][index] or {},
                    )
                )
            return records
        except Exception as exc:
            raise VectorStoreError(f"Could not retrieve chunks from Chroma: {exc}") from exc

    def delete_chunks(self, *, where: dict) -> int:
        """Delete chunks matching a required metadata filter and return the count."""
        if not isinstance(where, dict) or not where:
            raise VectorStoreInputError("A non-empty metadata filter is required for deletion")
        try:
            matches = self._collection.get(where=where, include=["metadatas"])
            chunk_ids = matches["ids"]
            if not chunk_ids:
                return 0
            self._collection.delete(ids=chunk_ids)
            return len(chunk_ids)
        except Exception as exc:
            raise VectorStoreError(f"Could not delete chunks from Chroma: {exc}") from exc

    def search(
        self, query_embedding: object, top_k: int = 5, where: dict | None = None
    ) -> list[SearchResult]:
        """Return the nearest chunks for a supplied query vector."""
        if not isinstance(top_k, int) or top_k <= 0:
            raise VectorStoreInputError("top_k must be a positive integer")
        try:
            raw_query = np.asarray(query_embedding, dtype=np.float32)
        except (TypeError, ValueError) as exc:
            raise VectorStoreInputError("Query embedding must be a numeric vector") from exc
        if raw_query.shape == (self.embedding_dimension,):
            raw_query = raw_query.reshape(1, self.embedding_dimension)
        query = self._embedding_matrix(raw_query, expected_rows=1)[0]
        try:
            if self._collection.count() == 0:
                return []
            query_options = {"where": where} if where else {}
            result = self._collection.query(
                query_embeddings=[query.tolist()],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
                **query_options,
            )
            matches = []
            for chunk_id, text, metadata, distance in zip(
                result["ids"][0],
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
            ):
                distance_value = float(distance)
                matches.append(
                    SearchResult(
                        id=chunk_id,
                        text=text,
                        metadata=metadata or {},
                        distance=distance_value,
                        similarity=1.0 - distance_value,
                    )
                )
            return matches
        except Exception as exc:
            raise VectorStoreError(f"Chroma similarity search failed: {exc}") from exc

