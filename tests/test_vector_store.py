import numpy as np
import pytest

from rag_assistant.text_splitter import TextChunk
from rag_assistant.vector_store import (
    ChromaVectorStore,
    DuplicateIDError,
    VectorStoreError,
    VectorStoreInputError,
)


def make_chunks():
    return [
        TextChunk("Reset a forgotten password", {"page_number": 1, "chunk_index": 0}),
        TextChunk("Recover a lost login password", {"page_number": 2, "chunk_index": 1}),
        TextChunk("The Pacific Ocean is very large", {"page_number": 3, "chunk_index": 2}),
    ]


def make_embeddings():
    vectors = np.zeros((3, 384), dtype=np.float32)
    vectors[0, 0] = 1.0
    vectors[1, 0] = 0.9
    vectors[1, 1] = np.sqrt(1.0 - 0.9**2)
    vectors[2, 2] = 1.0
    return vectors


def test_adds_supplied_vectors_and_retrieves_text_metadata_and_ids(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    chunks = make_chunks()
    embeddings = make_embeddings()

    ids = store.add_chunks(chunks, embeddings, ids=["reset-a", "reset-b", "ocean"])
    stored = store.get_chunks(ids=["reset-a", "ocean"])

    assert ids == ["reset-a", "reset-b", "ocean"]
    assert [item.id for item in stored] == ["reset-a", "ocean"]
    assert stored[0].text == chunks[0].text
    assert stored[0].metadata == chunks[0].metadata
    np.testing.assert_allclose(stored[0].embedding, embeddings[0])


def test_generates_unique_ids_when_none_are_supplied(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    ids = store.add_chunks(make_chunks(), make_embeddings())

    assert len(ids) == 3
    assert len(set(ids)) == 3


def test_similarity_search_returns_nearest_chunk_first(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    store.add_chunks(make_chunks(), make_embeddings(), ids=["reset-a", "reset-b", "ocean"])

    results = store.search(make_embeddings()[0], top_k=2)

    assert [result.id for result in results] == ["reset-a", "reset-b"]
    assert results[0].similarity > results[1].similarity
    assert results[0].metadata["page_number"] == 1


def test_similarity_search_filters_chunks_by_account_owner(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    chunks = [
        TextChunk("Private account A text", {"user_id": "user-a"}),
        TextChunk("Private account B text", {"user_id": "user-b"}),
    ]
    vectors = np.zeros((2, 384), dtype=np.float32)
    vectors[:, 0] = 1.0
    store.add_chunks(chunks, vectors, ids=["private-a", "private-b"])

    results = store.search(vectors[0], top_k=5, where={"user_id": "user-a"})

    assert [result.id for result in results] == ["private-a"]


def test_delete_chunks_removes_only_matches_in_the_metadata_filter(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    chunks = [
        TextChunk("Owner A document", {"user_id": "user-a", "document_id": "doc-a"}),
        TextChunk("Owner B document", {"user_id": "user-b", "document_id": "doc-b"}),
    ]
    vectors = np.zeros((2, 384), dtype=np.float32)
    vectors[:, 0] = 1.0
    store.add_chunks(chunks, vectors, ids=["owner-a", "owner-b"])

    deleted = store.delete_chunks(
        where={
            "$and": [
                {"user_id": "user-a"},
                {"document_id": "doc-a"},
            ]
        }
    )

    assert deleted == 1
    assert [chunk.id for chunk in store.get_chunks()] == ["owner-b"]


def test_empty_add_and_search_are_safe(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")

    assert store.add_chunks([], np.empty((0, 384), dtype=np.float32)) == []
    assert store.get_chunks() == []
    assert store.search(np.ones(384, dtype=np.float32)) == []


def test_duplicate_ids_in_request_are_rejected(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")

    with pytest.raises(DuplicateIDError, match="Duplicate IDs"):
        store.add_chunks(make_chunks()[:2], make_embeddings()[:2], ids=["same", "same"])


def test_duplicate_ids_already_in_collection_are_rejected(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    store.add_chunks(make_chunks()[:1], make_embeddings()[:1], ids=["existing"])

    with pytest.raises(DuplicateIDError, match="already exist"):
        store.add_chunks(make_chunks()[:1], make_embeddings()[:1], ids=["existing"])


def test_invalid_embedding_dimensions_and_non_finite_values_are_rejected(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    with pytest.raises(VectorStoreInputError, match="Embedding shape"):
        store.add_chunks(make_chunks()[:1], np.zeros((1, 12), dtype=np.float32))

    bad_vector = make_embeddings()[:1]
    bad_vector[0, 0] = np.nan
    with pytest.raises(VectorStoreInputError, match="finite"):
        store.add_chunks(make_chunks()[:1], bad_vector)


def test_invalid_text_and_metadata_are_rejected(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma")
    with pytest.raises(VectorStoreInputError, match="Chunk text"):
        store.add_chunks([TextChunk(" ", {})], np.ones((1, 384), dtype=np.float32))
    with pytest.raises(VectorStoreInputError, match="string, number, or boolean"):
        store.add_chunks(
            [TextChunk("valid text", {"tags": ["nested"]})],
            np.ones((1, 384), dtype=np.float32),
        )


def test_database_open_errors_are_reported_clearly(tmp_path):
    database_file = tmp_path / "not-a-directory"
    database_file.write_text("occupied", encoding="utf-8")

    with pytest.raises(VectorStoreError, match="Could not open Chroma database"):
        ChromaVectorStore(database_file)
