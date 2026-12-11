"""Streamlit user interface for the local document assistant."""

from __future__ import annotations

import os
import json
from typing import Any

import httpx
import streamlit as st

DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
HEALTH_TIMEOUT_SECONDS = 3.0
UPLOAD_TIMEOUT_SECONDS = 180.0
QUESTION_TIMEOUT_SECONDS = 300.0


class BackendAPIError(RuntimeError):
    """Raised when the FastAPI backend is unavailable or returns an error."""


def configured_api_base_url() -> str:
    """Read the backend URL from the environment, with a local default."""
    return os.getenv("RAG_API_BASE_URL", DEFAULT_API_BASE_URL).strip().rstrip("/")


def _endpoint(base_url: str, path: str) -> str:
    base = base_url.strip().rstrip("/") if isinstance(base_url, str) else ""
    if not base:
        raise BackendAPIError("Enter a FastAPI base URL in the sidebar.")
    return f"{base}{path}"


def _decode_response(response: httpx.Response) -> dict[str, Any]:
    try:
        if response.is_error:
            try:
                detail = response.json().get("detail", response.text)
            except (ValueError, AttributeError):
                detail = response.text
            raise BackendAPIError(f"Backend returned HTTP {response.status_code}: {detail}")
        payload = response.json()
    except BackendAPIError:
        raise
    except (ValueError, AttributeError) as exc:
        raise BackendAPIError("The backend returned an invalid JSON response.") from exc
    if not isinstance(payload, dict):
        raise BackendAPIError("The backend response was not a JSON object.")
    return payload


def _request_json(method: str, url: str, *, timeout: float, **kwargs: Any) -> dict[str, Any]:
    try:
        response = httpx.request(method, url, timeout=timeout, **kwargs)
    except httpx.TimeoutException as exc:
        raise BackendAPIError("The backend request timed out. Please try again.") from exc
    except httpx.RequestError as exc:
        raise BackendAPIError(
            "Could not connect to the FastAPI backend. Check that it is running and the URL is correct."
        ) from exc
    return _decode_response(response)


def check_backend(base_url: str) -> dict[str, Any]:
    """Call the backend health endpoint."""
    response = _request_json(
        "GET",
        _endpoint(base_url, "/health"),
        timeout=HEALTH_TIMEOUT_SECONDS,
    )
    if response.get("status") != "ok":
        raise BackendAPIError("The FastAPI backend did not report a healthy status.")
    return response


def upload_pdf(base_url: str, filename: str, content: bytes) -> dict[str, Any]:
    """Upload one PDF using the backend's existing upload endpoint."""
    if not filename.lower().endswith(".pdf"):
        raise BackendAPIError("Please select a PDF file.")
    return _request_json(
        "POST",
        _endpoint(base_url, "/documents/upload"),
        timeout=UPLOAD_TIMEOUT_SECONDS,
        files={"file": (filename, content, "application/pdf")},
    )


def ask_backend(base_url: str, question: str, top_k: int = 5) -> dict[str, Any]:
    """Ask the backend to run the existing RAG pipeline."""
    if not isinstance(question, str) or not question.strip():
        raise BackendAPIError("Enter a question before sending it.")
    return _request_json(
        "POST",
        _endpoint(base_url, "/ask"),
        timeout=QUESTION_TIMEOUT_SECONDS,
        json={"question": question, "top_k": top_k},
    )


def ask_backend_stream(base_url: str, question: str, top_k: int = 5):
    """Yield NDJSON events from the optional FastAPI streaming endpoint."""
    if not isinstance(question, str) or not question.strip():
        raise BackendAPIError("Enter a question before sending it.")
    try:
        with httpx.stream(
            "POST",
            _endpoint(base_url, "/ask/stream"),
            timeout=QUESTION_TIMEOUT_SECONDS,
            json={"question": question, "top_k": top_k},
        ) as response:
            if response.is_error:
                response.read()
                _decode_response(response)
            for line in response.iter_lines():
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise BackendAPIError("The backend returned an invalid stream event.") from exc
                if not isinstance(event, dict):
                    raise BackendAPIError("The backend returned an invalid stream event.")
                if event.get("type") == "error":
                    raise BackendAPIError(str(event.get("message", "Streaming request failed.")))
                yield event
    except httpx.TimeoutException as exc:
        raise BackendAPIError("The backend request timed out. Please try again.") from exc
    except httpx.RequestError as exc:
        raise BackendAPIError(
            "Could not connect to the FastAPI backend. Check that it is running and the URL is correct."
        ) from exc


def _show_sources(sources: list[dict[str, Any]]) -> None:
    if not sources:
        return
    with st.expander("Sources", expanded=False):
        for source in sources:
            details = []
            filename = source.get("document_name")
            page_number = source.get("page_number")
            chunk_id = source.get("chunk_id")
            if filename:
                details.append(str(filename))
            if page_number is not None:
                details.append(f"page {page_number}")
            if chunk_id:
                details.append(f"reference {chunk_id}")
            st.caption(" · ".join(details) if details else "Source details unavailable")


def main() -> None:
    st.set_page_config(
        page_title="Local Document Assistant",
        page_icon="📄",
        layout="centered",
    )
    st.title("Local Document Assistant")
    st.caption("Ask questions about your PDFs. Answers are generated locally with Ollama.")

    st.session_state.setdefault("api_base_url", configured_api_base_url())
    st.session_state.setdefault("uploaded_documents", [])
    st.session_state.setdefault("chat_history", [])

    with st.sidebar:
        st.header("Backend")
        api_base_url = st.text_input("FastAPI base URL", key="api_base_url")
        if st.button("Check backend"):
            try:
                check_backend(api_base_url)
                st.success("FastAPI is ready.")
            except BackendAPIError as exc:
                st.error(str(exc))
        stream_answers = st.checkbox("Stream generated answers", value=True)

        st.header("Your documents")
        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=["pdf"],
            accept_multiple_files=True,
            help="You can upload more than one PDF. Each file is sent to the API separately.",
        )
        if st.button("Upload PDFs", disabled=not uploaded_files):
            for uploaded_file in uploaded_files or []:
                try:
                    with st.spinner(f"Uploading {uploaded_file.name}…"):
                        result = upload_pdf(
                            api_base_url,
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                        )
                    st.session_state.uploaded_documents.append(
                        {
                            "filename": result.get("filename", uploaded_file.name),
                            "chunk_count": result.get("chunk_count", 0),
                            "status": "Uploaded",
                        }
                    )
                    st.success(
                        f"{uploaded_file.name} uploaded "
                        f"({result.get('chunk_count', 0)} text chunks indexed)."
                    )
                except BackendAPIError as exc:
                    st.error(f"Could not upload {uploaded_file.name}: {exc}")

        if st.session_state.uploaded_documents:
            for document in st.session_state.uploaded_documents:
                st.write(f"✅ {document['filename']} — {document['status']}")
        else:
            st.caption("No documents uploaded in this session yet.")

        if st.button("Clear chat", disabled=not st.session_state.chat_history):
            st.session_state.chat_history = []
            st.rerun()

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                _show_sources(message.get("sources", []))

    has_documents = bool(st.session_state.uploaded_documents)
    if not has_documents:
        st.info("Upload a PDF in the sidebar before asking a question.")

    question = st.chat_input("Ask a question about your documents…", disabled=not has_documents)
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                sources = []
                if stream_answers:
                    def answer_deltas():
                        nonlocal sources
                        for event in ask_backend_stream(api_base_url, question):
                            if event.get("type") == "answer_delta":
                                yield event.get("text", "")
                            elif event.get("type") == "sources":
                                sources = event.get("sources", [])

                    with st.spinner("Searching your documents…"):
                        answer = st.write_stream(answer_deltas())
                else:
                    with st.spinner("Searching your documents and preparing an answer…"):
                        result = ask_backend(api_base_url, question)
                    answer = result.get("answer")
                    sources = result.get("sources", [])
                if not isinstance(answer, str) or not answer.strip():
                    raise BackendAPIError("The backend returned an empty answer.")
                if not isinstance(sources, list):
                    sources = []
                if not stream_answers:
                    st.markdown(answer)
                _show_sources(sources)
                st.session_state.chat_history.append(
                    {"role": "assistant", "content": answer, "sources": sources}
                )
            except BackendAPIError as exc:
                st.error(f"I could not answer that question: {exc}")


if __name__ == "__main__":
    main()
