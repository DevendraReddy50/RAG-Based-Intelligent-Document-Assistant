"""Hugging Face text embeddings for the local RAG assistant."""

from __future__ import annotations

from functools import lru_cache
import logging
import time
from typing import Iterable

import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384
logger = logging.getLogger(__name__)


class EmbeddingInputError(ValueError):
    """Raised when the supplied text cannot be embedded safely."""


class EmbeddingModelError(RuntimeError):
    """Raised when the cached embedding model cannot be loaded or used."""


@lru_cache(maxsize=1)
def _load_model() -> SentenceTransformer:
    """Load the already-cached model once and never fetch it from the network."""
    try:
        return SentenceTransformer(MODEL_NAME, local_files_only=True)
    except Exception as exc:
        raise EmbeddingModelError(
            f"Could not load the cached model {MODEL_NAME!r}. "
            "Check that its Hugging Face snapshot is available locally."
        ) from exc


def _validate_texts(texts: Iterable[str] | str) -> list[str]:
    if isinstance(texts, (str, bytes)):
        raise EmbeddingInputError("Provide a sequence of text strings, not one string.")
    try:
        items = list(texts)
    except TypeError as exc:
        raise EmbeddingInputError("Texts must be an iterable of strings.") from exc

    for index, text in enumerate(items):
        if not isinstance(text, str):
            raise EmbeddingInputError(f"Text at index {index} must be a string.")
        if not text.strip():
            raise EmbeddingInputError(f"Text at index {index} must not be empty.")
    return items


def embed_texts(texts: Iterable[str]) -> np.ndarray:
    """Encode multiple texts as normalized float32 vectors with 384 values each.

    An empty iterable returns an empty array of shape ``(0, 384)`` without
    loading the model. Non-empty input uses the local Hugging Face cache only.
    """
    items = _validate_texts(texts)
    if not items:
        return np.empty((0, EMBEDDING_DIMENSION), dtype=np.float32)

    started = time.perf_counter()
    try:
        model = _load_model()
        vectors = np.asarray(
            model.encode(
                items,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            ),
            dtype=np.float32,
        )
    except EmbeddingModelError:
        raise
    except Exception as exc:
        raise EmbeddingModelError(f"Could not generate text embeddings: {exc}") from exc

    expected_shape = (len(items), EMBEDDING_DIMENSION)
    if vectors.shape != expected_shape:
        raise EmbeddingModelError(
            f"The embedding model returned shape {vectors.shape}; expected {expected_shape}."
        )
    if not np.isfinite(vectors).all():
        raise EmbeddingModelError("The embedding model returned NaN or infinite values.")

    logger.info(
        "Embedding batch completed: count=%d elapsed_ms=%.2f",
        len(items),
        (time.perf_counter() - started) * 1000,
    )
    return vectors


def embed_text(text: str) -> np.ndarray:
    """Encode one non-empty text as a normalized float32 vector of length 384."""
    if not isinstance(text, str):
        raise EmbeddingInputError("Text must be a string.")
    if not text.strip():
        raise EmbeddingInputError("Text must not be empty.")
    return embed_texts([text])[0]
