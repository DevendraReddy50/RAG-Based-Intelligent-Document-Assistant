import numpy as np
import pytest

from rag_assistant.retrieval import (
    RetrievalError,
    RetrievalInputError,
    RetrievalPipeline,
)
from rag_assistant.semantic_search import SemanticSearch, SemanticSearchError
from rag_assistant.text_splitter import TextChunk
from rag_assistant.vector_store import ChromaVectorStore


def make_pipeline(tmp_path, monkeypatch, *, add_documents=True):
    store = ChromaVectorStore(tmp_path / "chroma")
    query_vector = np.zeros(384, dtype=np.float32)
    query_vector[0] = 1.0
    if add_documents:
        chunks = [
            TextChunk(
                "Instructions for resetting an account password.",
                {
                    "document_name": "account_guide.pdf",
                    "page_number": 7,
                    "chunk_index": 0,
                    "section": "Account access",
                },
            ),
            TextChunk(
                "How to recover a forgotten login password.",
                {"document_name": "login_faq.pdf", "page_number": 2, "chunk_index": 1},
            ),
            TextChunk(
                "The Pacific Ocean is the largest ocean.",
                {"document_name": "geography.pdf", "page_number": 10, "chunk_index": 2},
            ),
        ]
        vectors = np.zeros((3, 384), dtype=np.float32)
        vectors[0, 0] = 1.0
        vectors[1, 0] = 0.9
        vectors[1, 1] = np.sqrt(1.0 - 0.9**2)
        vectors[2, 2] = 1.0
        store.add_chunks(chunks, vectors, ids=["account-p7-c0", "login-p2-c1", "geo-p10-c2"])

    monkeypatch.setattr(
        "rag_assistant.semantic_search.embed_text",
        lambda _query: query_vector,
    )
    return RetrievalPipeline(SemanticSearch(store))


def test_retrieval_formats_source_page_id_metadata_and_scores(tmp_path, monkeypatch):
    pipeline = make_pipeline(tmp_path, monkeypatch)

    result = pipeline.retrieve("How can I reset an account password?", top_k=2)

    assert result.question == "How can I reset an account password?"
    assert len(result.chunks) == 2
    first = result.chunks[0]
    assert first.chunk_id == "account-p7-c0"
    assert first.document_name == "account_guide.pdf"
    assert first.page_number == 7
    assert first.metadata["section"] == "Account access"
    assert first.similarity > result.chunks[1].similarity
    assert first.distance >= 0.0
    assert "account_guide.pdf, page 7" in result.context
    assert first.text in result.context
    assert "Chunk ID:" not in result.context
    assert "Similarity:" not in result.context
    assert "Metadata:" not in result.context


def test_default_top_k_returns_available_matches(tmp_path, monkeypatch):
    pipeline = make_pipeline(tmp_path, monkeypatch)

    result = pipeline.retrieve("password help")

    assert len(result.chunks) == 3


def test_empty_collection_returns_empty_structured_context(tmp_path, monkeypatch):
    pipeline = make_pipeline(tmp_path, monkeypatch, add_documents=False)

    result = pipeline.retrieve("question with no matching documents")

    assert result.chunks == ()
    assert result.context == ""


@pytest.mark.parametrize("question", ["", "  ", None])
def test_invalid_questions_are_rejected(tmp_path, monkeypatch, question):
    pipeline = make_pipeline(tmp_path, monkeypatch)

    with pytest.raises(RetrievalInputError):
        pipeline.retrieve(question)


@pytest.mark.parametrize("top_k", [0, -1, 1.2, True])
def test_invalid_top_k_is_rejected(tmp_path, monkeypatch, top_k):
    pipeline = make_pipeline(tmp_path, monkeypatch)

    with pytest.raises(RetrievalInputError, match="positive integer"):
        pipeline.retrieve("valid question", top_k=top_k)


def test_semantic_retrieval_errors_are_reported(tmp_path, monkeypatch):
    pipeline = make_pipeline(tmp_path, monkeypatch)
    monkeypatch.setattr(
        pipeline.semantic_search,
        "search",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(SemanticSearchError("database unavailable")),
    )

    with pytest.raises(RetrievalError, match="Could not retrieve document context"):
        pipeline.retrieve("valid question")
