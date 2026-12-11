"""Opt-in local Ollama integration test; skipped in normal test runs."""

import os

import pytest

from rag_assistant.llm import OllamaLLM
from rag_assistant.rag_pipeline import RAGPipeline
from rag_assistant.retrieval import RetrievalResult, RetrievedChunk

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_OLLAMA_LIVE_TEST") != "1",
    reason="Set RUN_OLLAMA_LIVE_TEST=1 to call the local Ollama model.",
)


class OneFactRetrieval:
    def retrieve(self, question: str, top_k: int = 5) -> RetrievalResult:
        chunk = RetrievedChunk(
            chunk_id="verification-p1-c1",
            text="The local test phrase is ORCHID-47.",
            document_name="verification.pdf",
            page_number=1,
            metadata={"document_name": "verification.pdf", "page_number": 1},
            similarity=1.0,
            distance=0.0,
        )
        context = (
            "Document: verification.pdf\nPage: 1\n"
            "Chunk ID: verification-p1-c1\nText:\n"
            "The local test phrase is ORCHID-47."
        )
        return RetrievalResult(question=question, chunks=(chunk,), context=context)


def test_local_ollama_answers_from_supplied_context():
    response = RAGPipeline(OneFactRetrieval(), OllamaLLM()).answer(
        "What is the local test phrase?",
        top_k=1,
    )

    assert "ORCHID-47" in response.answer
    assert response.sources[0].document_name == "verification.pdf"
    assert response.sources[0].page_number == 1
