from unittest.mock import Mock

import numpy as np
from fastapi.testclient import TestClient

from rag_assistant.main import create_app
from rag_assistant.pdf_loader import PDFPage
from rag_assistant.rag_pipeline import (
    RAGGenerationError,
    RAGResponse,
    RAGRetrievalError,
    RAGTimeoutError,
    SourceReference,
)
from rag_assistant.text_splitter import TextChunk


def authenticate(client):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "StrongPassword1!",
            "confirm_password": "StrongPassword1!",
        },
    )
    assert response.status_code == 201
    user_id = response.json()["user"]["id"]
    client.headers.update({"Authorization": f"Bearer {response.json()['access_token']}"})
    client.auth_user_id = user_id
    return user_id


class FakeVectorStore:
    def __init__(self):
        self.chunks = None
        self.embeddings = None
        self.deleted_filter = None
        self.delete_count = 1

    def add_chunks(self, chunks, embeddings):
        self.chunks = chunks
        self.embeddings = embeddings
        return [f"test-id-{index}" for index, _ in enumerate(chunks, start=1)]

    def delete_chunks(self, *, where):
        self.deleted_filter = where
        return self.delete_count


def make_upload_app(*, max_bytes=1024):
    store = FakeVectorStore()
    extractor = Mock(return_value=[PDFPage(1, "Extracted PDF text")])
    chunker = Mock(return_value=[TextChunk("Extracted PDF text", {"page_number": 1, "chunk_index": 0})])
    embedder = Mock(return_value=np.ones((1, 384), dtype=np.float32))
    app = create_app(
        max_upload_size_bytes=max_bytes,
        auth_database_url="sqlite:///:memory:",
        jwt_secret="test-jwt-secret-that-is-at-least-32-bytes-long",
        vector_store=store,
        page_extractor=extractor,
        page_chunker=chunker,
        text_embedder=embedder,
    )
    client = TestClient(app)
    authenticate(client)
    return client, store, extractor, chunker, embedder


def test_health_endpoint():
    client, *_ = make_upload_app()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_pdf_upload_runs_processing_and_stores_source_metadata():
    client, store, extractor, chunker, embedder = make_upload_app()

    response = client.post(
        "/documents/upload",
        files={"file": ("account-guide.pdf", b"%PDF-1.7 sample", "application/pdf")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "account-guide.pdf"
    assert body["document_id"]
    assert body["page_count"] == 1
    assert body["chunk_count"] == 1
    assert body["chunk_ids"] == ["test-id-1"]
    extractor.assert_called_once_with(b"%PDF-1.7 sample")
    chunker.assert_called_once()
    embedder.assert_called_once_with(["Extracted PDF text"])
    assert store.chunks[0].metadata["document_name"] == "account-guide.pdf"
    assert store.chunks[0].metadata["user_id"] == client.auth_user_id
    assert store.chunks[0].metadata["document_id"] == body["document_id"]
    assert store.embeddings.shape == (1, 384)


def test_delete_document_scopes_to_owner_and_document_id():
    client, store, *_ = make_upload_app()

    response = client.delete("/documents/document-123")

    assert response.status_code == 200
    assert response.json() == {"document_id": "document-123", "deleted_chunks": 1}
    assert store.deleted_filter == {
        "$and": [
            {"user_id": client.auth_user_id},
            {"document_id": "document-123"},
        ]
    }


def test_delete_document_returns_not_found_for_another_owner_or_missing_document():
    client, store, *_ = make_upload_app()
    store.delete_count = 0

    response = client.delete("/documents/not-owned")

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"


def test_upload_rejects_non_pdf_extension_and_content_type():
    client, _store, extractor, *_ = make_upload_app()

    wrong_extension = client.post(
        "/documents/upload",
        files={"file": ("notes.txt", b"%PDF-1.7 sample", "application/pdf")},
    )
    wrong_type = client.post(
        "/documents/upload",
        files={"file": ("notes.pdf", b"%PDF-1.7 sample", "text/plain")},
    )

    assert wrong_extension.status_code == 415
    assert wrong_type.status_code == 415
    extractor.assert_not_called()


def test_upload_rejects_oversized_and_invalid_pdf_content():
    client, _store, extractor, *_ = make_upload_app(max_bytes=16)

    too_large = client.post(
        "/documents/upload",
        files={"file": ("large.pdf", b"%PDF-1.7 too large", "application/pdf")},
    )
    invalid_pdf = client.post(
        "/documents/upload",
        files={"file": ("fake.pdf", b"not a PDF", "application/pdf")},
    )

    assert too_large.status_code == 413
    assert invalid_pdf.status_code == 415
    extractor.assert_not_called()


def make_rag_app(result=None, error=None):
    rag = Mock()
    if error is not None:
        rag.answer.side_effect = error
    else:
        rag.answer.return_value = result or RAGResponse(
            question="Where is the reset process?",
            answer="See the account guide [account-guide.pdf, page 1].",
            sources=(
                SourceReference(
                    document_name="account-guide.pdf",
                    page_number=1,
                    chunk_id="chunk-1",
                    metadata={"document_name": "account-guide.pdf", "page_number": 1},
                    similarity=0.95,
                    distance=0.05,
                ),
            ),
        )
    client = TestClient(
        create_app(
            rag_pipeline=rag,
            auth_database_url="sqlite:///:memory:",
            jwt_secret="test-jwt-secret-that-is-at-least-32-bytes-long",
        )
    )
    authenticate(client)
    return client, rag


def test_ask_returns_structured_answer_and_sources():
    client, rag = make_rag_app()

    response = client.post("/ask", json={"question": "Where is the reset process?", "top_k": 3})

    assert response.status_code == 200
    body = response.json()
    assert body["answer"].startswith("See the account guide")
    assert body["sources"][0]["document_name"] == "account-guide.pdf"
    assert body["sources"][0]["page_number"] == 1
    assert body["sources"][0]["chunk_id"] == "chunk-1"
    args, kwargs = rag.answer.call_args
    assert args == ("Where is the reset process?",)
    assert kwargs["top_k"] == 3
    assert kwargs["where"] == {"user_id": client.auth_user_id}


def test_streaming_ask_emits_json_lines_with_sources():
    client, rag = make_rag_app()
    rag.stream_answer.return_value = iter(
        [
            {"type": "answer_delta", "text": "Grounded answer."},
            {"type": "sources", "sources": [{"document_name": "account-guide.pdf"}]},
            {"type": "done"},
        ]
    )

    response = client.post("/ask/stream", json={"question": "Where is the reset process?"})

    assert response.status_code == 200
    events = [__import__("json").loads(line) for line in response.text.splitlines()]
    assert [event["type"] for event in events] == ["answer_delta", "sources", "done"]
    args, kwargs = rag.stream_answer.call_args
    assert args == ("Where is the reset process?",)
    assert kwargs["top_k"] == 5
    assert kwargs["where"] == {"user_id": client.auth_user_id}


def test_ask_validates_question_and_top_k():
    client, rag = make_rag_app()

    blank = client.post("/ask", json={"question": "   "})
    bad_top_k = client.post("/ask", json={"question": "Valid?", "top_k": 0})

    assert blank.status_code == 422
    assert bad_top_k.status_code == 422
    rag.answer.assert_not_called()


def test_ask_maps_timeout_and_pipeline_errors():
    timeout_client, _ = make_rag_app(error=RAGTimeoutError("timed out"))
    retrieval_client, _ = make_rag_app(error=RAGRetrievalError("storage unavailable"))
    generation_client, _ = make_rag_app(error=RAGGenerationError("model failed"))

    request = {"question": "What does the document say?"}
    assert timeout_client.post("/ask", json=request).status_code == 504
    assert retrieval_client.post("/ask", json=request).status_code == 503
    assert generation_client.post("/ask", json=request).status_code == 502


def test_upload_size_limit_must_be_positive():
    import pytest

    with pytest.raises(ValueError, match="positive integer"):
        create_app(max_upload_size_bytes=0)

