import json
from unittest.mock import Mock

import httpx
import pytest

import streamlit_app
from streamlit_app import BackendAPIError, ask_backend, check_backend, upload_pdf


def response(status_code=200, payload=None, text=""):
    content = json.dumps(payload) if payload is not None else text
    headers = {"content-type": "application/json"} if payload is not None else {}
    return httpx.Response(
        status_code,
        content=content,
        headers=headers,
        request=httpx.Request("GET", "http://test.local"),
    )


def test_health_check_calls_configured_fastapi_endpoint(monkeypatch):
    request = Mock(return_value=response(payload={"status": "ok"}))
    monkeypatch.setattr(streamlit_app.httpx, "request", request)

    result = check_backend("http://localhost:8000/")

    assert result == {"status": "ok"}
    request.assert_called_once_with(
        "GET", "http://localhost:8000/health", timeout=3.0
    )


def test_upload_sends_pdf_as_multipart(monkeypatch):
    request = Mock(return_value=response(payload={"filename": "guide.pdf", "chunk_count": 2}))
    monkeypatch.setattr(streamlit_app.httpx, "request", request)

    result = upload_pdf("http://localhost:8000", "guide.pdf", b"%PDF-test")

    assert result["chunk_count"] == 2
    args, kwargs = request.call_args
    assert args == ("POST", "http://localhost:8000/documents/upload")
    assert kwargs["files"]["file"] == ("guide.pdf", b"%PDF-test", "application/pdf")
    assert kwargs["timeout"] == streamlit_app.UPLOAD_TIMEOUT_SECONDS


def test_ask_sends_question_and_top_k_as_json(monkeypatch):
    request = Mock(return_value=response(payload={"answer": "From the PDF", "sources": []}))
    monkeypatch.setattr(streamlit_app.httpx, "request", request)

    result = ask_backend("http://localhost:8000", "What is stated?", top_k=3)

    assert result["answer"] == "From the PDF"
    request.assert_called_once_with(
        "POST",
        "http://localhost:8000/ask",
        timeout=streamlit_app.QUESTION_TIMEOUT_SECONDS,
        json={"question": "What is stated?", "top_k": 3},
    )


def test_streaming_ask_reads_ndjson_events(monkeypatch):
    stream = Mock()
    response_mock = Mock(is_error=False)
    response_mock.iter_lines.return_value = [
        '{"type":"answer_delta","text":"Answer"}',
        '{"type":"sources","sources":[]}',
    ]
    stream.__enter__ = Mock(return_value=response_mock)
    stream.__exit__ = Mock(return_value=False)
    request = Mock(return_value=stream)
    monkeypatch.setattr(streamlit_app.httpx, "stream", request)

    events = list(streamlit_app.ask_backend_stream("http://localhost:8000", "Question?"))

    assert [event["type"] for event in events] == ["answer_delta", "sources"]
    request.assert_called_once_with(
        "POST",
        "http://localhost:8000/ask/stream",
        timeout=streamlit_app.QUESTION_TIMEOUT_SECONDS,
        json={"question": "Question?", "top_k": 5},
    )


def test_backend_errors_are_friendly(monkeypatch):
    monkeypatch.setattr(
        streamlit_app.httpx,
        "request",
        Mock(side_effect=httpx.ConnectError("offline")),
    )
    with pytest.raises(BackendAPIError, match="Could not connect"):
        check_backend("http://localhost:8000")

    monkeypatch.setattr(
        streamlit_app.httpx,
        "request",
        Mock(side_effect=httpx.ReadTimeout("slow")),
    )
    with pytest.raises(BackendAPIError, match="timed out"):
        check_backend("http://localhost:8000")


def test_backend_http_error_and_invalid_input_are_reported(monkeypatch):
    monkeypatch.setattr(
        streamlit_app.httpx,
        "request",
        Mock(return_value=response(status_code=413, payload={"detail": "too large"})),
    )
    with pytest.raises(BackendAPIError, match="HTTP 413: too large"):
        check_backend("http://localhost:8000")

    with pytest.raises(BackendAPIError, match="select a PDF"):
        upload_pdf("http://localhost:8000", "notes.txt", b"text")
    with pytest.raises(BackendAPIError, match="Enter a question"):
        ask_backend("http://localhost:8000", "  ")
