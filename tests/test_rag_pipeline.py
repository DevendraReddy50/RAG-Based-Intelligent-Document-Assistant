from unittest.mock import Mock

import pytest

from rag_assistant.llm import OllamaLLMError, OllamaTimeoutError
from rag_assistant.rag_pipeline import (
    INSUFFICIENT_CONTEXT_ANSWER,
    RAGGenerationError,
    RAGInputError,
    RAGPipeline,
    RAGRetrievalError,
    RAGTimeoutError,
)
from rag_assistant.retrieval import (
    RetrievalError,
    RetrievalResult,
    RetrievedChunk,
)


def make_retrieval_result(question="What is the account reset procedure?", *, with_chunks=True):
    chunks = ()
    context = ""
    if with_chunks:
        chunks = (
            RetrievedChunk(
                chunk_id="guide-p4-c2",
                text="Use the account page to reset the password.",
                document_name="account_guide.pdf",
                page_number=4,
                metadata={"document_name": "account_guide.pdf", "page_number": 4, "section": "Accounts"},
                similarity=0.91,
                distance=0.09,
            ),
            RetrievedChunk(
                chunk_id="faq-p2-c1",
                text="A forgotten password can be reset from the login screen.",
                document_name="login_faq.pdf",
                page_number=2,
                metadata={"document_name": "login_faq.pdf", "page_number": 2},
                similarity=0.82,
                distance=0.18,
            ),
        )
        context = (
            "Document: account_guide.pdf\nPage: 4\nChunk ID: guide-p4-c2\n"
            "Text:\nUse the account page to reset the password."
        )
    return RetrievalResult(question=question, chunks=chunks, context=context)


def make_pipeline(retrieval_result=None):
    retrieval = Mock()
    retrieval.retrieve.return_value = retrieval_result or make_retrieval_result()
    llm = Mock()
    llm.generate_response.return_value = "Reset it from the account page [account_guide.pdf, page 4]."
    return RAGPipeline(retrieval, llm), retrieval, llm


def test_generates_grounded_answer_and_preserves_source_references():
    pipeline, retrieval, llm = make_pipeline()

    response = pipeline.answer("What is the account reset procedure?", top_k=2)

    retrieval.retrieve.assert_called_once_with("What is the account reset procedure?", top_k=2)
    prompt = llm.generate_response.call_args.args[0]
    assert "only the facts in the retrieved context" in prompt
    assert INSUFFICIENT_CONTEXT_ANSWER in prompt
    assert "account_guide.pdf" in prompt and "Page: 4" in prompt
    assert "What is the account reset procedure?" in prompt
    assert response.answer.startswith("Reset it")
    assert [source.chunk_id for source in response.sources] == ["guide-p4-c2", "faq-p2-c1"]
    assert response.sources[0].document_name == "account_guide.pdf"
    assert response.sources[0].page_number == 4
    assert response.sources[0].metadata["section"] == "Accounts"
    assert response.sources[0].similarity == 0.91
    assert response.sources[0].distance == 0.09


def test_streamed_answer_emits_fragments_and_sources():
    pipeline, retrieval, llm = make_pipeline()
    llm.generate_response_stream = Mock(return_value=iter(["A grounded ", "answer."]))

    events = list(pipeline.stream_answer("What is the account reset procedure?", top_k=2))

    assert [event["type"] for event in events] == [
        "answer_delta",
        "answer_delta",
        "sources",
        "done",
    ]
    assert events[0]["text"] + events[1]["text"] == "A grounded answer."
    assert events[2]["sources"][0]["document_name"] == "account_guide.pdf"
    retrieval.retrieve.assert_called_once_with(
        "What is the account reset procedure?", top_k=2
    )


def test_empty_retrieval_returns_fallback_without_calling_llm():
    pipeline, _retrieval, llm = make_pipeline(make_retrieval_result(with_chunks=False))

    response = pipeline.answer("Question with no document evidence")

    assert response.answer == INSUFFICIENT_CONTEXT_ANSWER
    assert response.sources == ()
    llm.generate_response.assert_not_called()


@pytest.mark.parametrize("question", ["", "  ", None])
def test_empty_or_invalid_question_is_rejected_before_retrieval(question):
    pipeline, retrieval, llm = make_pipeline()

    with pytest.raises(RAGInputError):
        pipeline.answer(question)

    retrieval.retrieve.assert_not_called()
    llm.generate_response.assert_not_called()


@pytest.mark.parametrize("top_k", [0, -1, 1.5, True])
def test_invalid_top_k_is_rejected_before_retrieval(top_k):
    pipeline, retrieval, _llm = make_pipeline()

    with pytest.raises(RAGInputError, match="positive integer"):
        pipeline.answer("A valid question", top_k=top_k)

    retrieval.retrieve.assert_not_called()


def test_retrieval_errors_are_reported():
    pipeline, retrieval, llm = make_pipeline()
    retrieval.retrieve.side_effect = RetrievalError("database unavailable")

    with pytest.raises(RAGRetrievalError, match="Could not retrieve"):
        pipeline.answer("Question")
    llm.generate_response.assert_not_called()


def test_llm_timeout_and_generation_errors_are_reported():
    pipeline, _retrieval, llm = make_pipeline()
    llm.generate_response.side_effect = OllamaTimeoutError("request timed out")
    with pytest.raises(RAGTimeoutError, match="timed out"):
        pipeline.answer("Question")

    llm.generate_response.side_effect = OllamaLLMError("service unavailable")
    with pytest.raises(RAGGenerationError, match="generation failed"):
        pipeline.answer("Question")


def test_empty_llm_answer_is_rejected():
    pipeline, _retrieval, llm = make_pipeline()
    llm.generate_response.return_value = "  "

    with pytest.raises(RAGGenerationError, match="empty answer"):
        pipeline.answer("Question")

