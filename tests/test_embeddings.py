import numpy as np
import pytest

from rag_assistant.embeddings import (
    EMBEDDING_DIMENSION,
    EmbeddingInputError,
    embed_text,
    embed_texts,
)

SENTENCES = [
    "How can I reset my forgotten account password?",
    "Steps to recover or change a lost login password.",
    "The Pacific Ocean is the largest ocean on Earth.",
]


@pytest.fixture(scope="module")
def sample_vectors():
    return embed_texts(SENTENCES)


def test_single_text_returns_normalized_float32_vector():
    vector = embed_text(SENTENCES[0])

    assert isinstance(vector, np.ndarray)
    assert vector.shape == (EMBEDDING_DIMENSION,)
    assert vector.dtype == np.float32
    assert np.isfinite(vector).all()
    assert np.linalg.norm(vector) == pytest.approx(1.0, abs=1e-5)


def test_multiple_texts_return_one_vector_per_text(sample_vectors):
    assert sample_vectors.shape == (len(SENTENCES), EMBEDDING_DIMENSION)


def test_embedding_dimensions_are_384(sample_vectors):
    assert all(vector.shape == (384,) for vector in sample_vectors)


def test_embedding_vectors_are_float32_and_finite(sample_vectors):
    assert sample_vectors.dtype == np.float32
    assert np.isfinite(sample_vectors).all()


def test_empty_sequence_returns_empty_float32_matrix():
    vectors = embed_texts([])

    assert vectors.shape == (0, EMBEDDING_DIMENSION)
    assert vectors.dtype == np.float32


@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_single_text_rejects_empty_or_invalid_input(value):
    with pytest.raises(EmbeddingInputError):
        embed_text(value)


def test_multiple_texts_rejects_invalid_items_and_string_input():
    with pytest.raises(EmbeddingInputError, match="index 1"):
        embed_texts(["valid text", 42])
    with pytest.raises(EmbeddingInputError, match="not one string"):
        embed_texts("a single string")
    with pytest.raises(EmbeddingInputError, match="index 1"):
        embed_texts(["valid text", "  "])


def test_related_sentences_are_more_similar_than_unrelated_ones(sample_vectors):
    related_similarity = float(sample_vectors[0] @ sample_vectors[1])
    unrelated_similarity = float(sample_vectors[0] @ sample_vectors[2])

    assert related_similarity > unrelated_similarity
