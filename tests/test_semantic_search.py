import numpy as np
import pytest

from rag_assistant.text_splitter import TextChunk
from rag_assistant.vector_store import ChromaVectorStore, VectorStoreError
from rag_assistant.semantic_search import (
    SemanticSearch,
    SemanticSearchError,
    SemanticSearchInputError,
)


def add_sample_documents(store):
    chunks = [
        TextChunk("Reset a forgotten account password", {"page_number": 1}),
        TextChunk("Recover a lost login password", {"page_number": 2}),
        TextChunk("The Pacific Ocean is very large", {"page_number": 3}),
    ]
    vectors = np.zeros((3, 384), dtype=np.float32)
    vectors[0, 0] = 1.0
    vectors[1, 0] = 0.9
    vectors[1, 1] = np.sqrt(1.0 - 0.9**2)
    vectors[2, 2] = 1.0
    store.add_chunks(chunks, vectors, ids=["reset-a", "reset-b", "ocean"])
    return vectors[0]


def test_natural_language_query_returns_complete_top_k_results(tmp_path, monkeypatch):
    store = ChromaVectorStore(tmp_path / "chroma")
    query_vector = add_sample_documents(store)
    embedded_queries = []

    def fake_embed_text(query):
        embedded_queries.append(query)
        return query_vector

    monkeypatch.setattr("rag_assistant.semantic_search.embed_text", fake_embed_text)
    searcher = SemanticSearch(store)

    results = searcher.search("How do I change my forgotten password?", top_k=2)

    assert embedded_queries == ["How do I change my forgotten password?"]
    assert len(results) == 2
    assert results[0].id == "reset-a"
    assert "password" in results[0].text
    assert results[0].metadata["page_number"] == 1
    assert results[0].distance >= 0.0
    assert results[0].similarity > results[1].similarity


def test_default_top_k_is_five_and_caps_at_available_results(tmp_path, monkeypatch):
    store = ChromaVectorStore(tmp_path / "chroma")
    query_vector = add_sample_documents(store)
    monkeypatch.setattr("rag_assistant.semantic_search.embed_text", lambda _query: query_vector)

    results = SemanticSearch(store).search("password reset")

    assert len(results) == 3


def test_empty_collection_returns_no_results(tmp_path, monkeypatch):
    store = ChromaVectorStore(tmp_path / "chroma")
    monkeypatch.setattr(
        "rag_assistant.semantic_search.embed_text",
        lambda _query: np.ones(384, dtype=np.float32),
    )

    assert SemanticSearch(store).search("search the empty collection") == []


def test_empty_or_non_string_query_is_rejected_before_embedding(tmp_path, monkeypatch):
    store = ChromaVectorStore(tmp_path / "chroma")
    monkeypatch.setattr(
        "rag_assistant.semantic_search.embed_text",
        lambda _query: pytest.fail("Embedding should not run for an invalid query"),
    )
    searcher = SemanticSearch(store)

    with pytest.raises(SemanticSearchInputError, match="must not be empty"):
        searcher.search("  ")
    with pytest.raises(SemanticSearchInputError, match="must be a string"):
        searcher.search(None)


@pytest.mark.parametrize("top_k", [0, -1, 1.5, True])
def test_invalid_top_k_is_rejected(tmp_path, top_k):
    searcher = SemanticSearch(ChromaVectorStore(tmp_path / "chroma"))

    with pytest.raises(SemanticSearchInputError, match="positive integer"):
        searcher.search("valid query", top_k=top_k)


def test_embedding_and_database_errors_are_reported_clearly(tmp_path, monkeypatch):
    store = ChromaVectorStore(tmp_path / "chroma")
    searcher = SemanticSearch(store)
    monkeypatch.setattr(
        "rag_assistant.semantic_search.embed_text",
        lambda _query: (_ for _ in ()).throw(RuntimeError("model unavailable")),
    )
    with pytest.raises(SemanticSearchError, match="Query embedding failed"):
        searcher.search("valid query")

    monkeypatch.setattr(
        "rag_assistant.semantic_search.embed_text",
        lambda _query: np.ones(384, dtype=np.float32),
    )
    monkeypatch.setattr(
        store,
        "search",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(VectorStoreError("database offline")),
    )
    with pytest.raises(SemanticSearchError, match="Could not search the vector database"):
        searcher.search("valid query")
