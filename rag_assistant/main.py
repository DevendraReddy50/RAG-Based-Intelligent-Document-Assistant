"""FastAPI endpoints for PDF ingestion and document-grounded questions."""

from __future__ import annotations

import os
import json
import logging
from pathlib import PureWindowsPath
from pathlib import Path
import secrets
import threading
from typing import Any, Callable
from uuid import uuid4

import numpy as np
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

from .auth import AuthBase, AuthContext, auth_router, current_user
from .embeddings import EmbeddingModelError, embed_texts
from .llm import OllamaLLM
from .pdf_loader import PDFExtractionError, PDFPage, extract_pdf_pages
from .rag_pipeline import (
    RAGGenerationError,
    RAGInputError,
    RAGPipeline,
    RAGResponse,
    RAGRetrievalError,
    RAGTimeoutError,
)
from .retrieval import RetrievalPipeline
from .semantic_search import SemanticSearch
from .text_splitter import TextChunk, split_pages
from .vector_store import (
    ChromaVectorStore,
    VectorStoreError,
    VectorStoreInputError,
)

DEFAULT_MAX_UPLOAD_SIZE_BYTES = 10 * 1024 * 1024
ALLOWED_PDF_CONTENT_TYPES = {"application/pdf", "application/octet-stream"}


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=12_000)
    top_k: int = Field(default=5, ge=1, le=50)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value


class SourceResponse(BaseModel):
    document_name: str | None
    page_number: int | str | None
    chunk_id: str
    metadata: dict[str, Any]
    similarity: float
    distance: float


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceResponse]


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    page_count: int
    chunk_count: int
    chunk_ids: list[str]
    message: str


class DeleteDocumentResponse(BaseModel):
    document_id: str
    deleted_chunks: int


def _max_upload_size_from_environment() -> int:
    raw_value = os.getenv("RAG_MAX_UPLOAD_SIZE_BYTES")
    if raw_value is None:
        return DEFAULT_MAX_UPLOAD_SIZE_BYTES
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError("RAG_MAX_UPLOAD_SIZE_BYTES must be an integer") from exc
    if value <= 0:
        raise ValueError("RAG_MAX_UPLOAD_SIZE_BYTES must be greater than zero")
    return value


def _safe_filename(filename: str | None) -> str:
    if not filename:
        return ""
    return PureWindowsPath(filename.replace("/", "\\")).name


def create_app(
    *,
    max_upload_size_bytes: int | None = None,
    vector_store: Any | None = None,
    rag_pipeline: Any | None = None,
    page_extractor: Callable[[bytes], list[PDFPage]] | None = None,
    page_chunker: Callable[..., list[TextChunk]] | None = None,
    text_embedder: Callable[[list[str]], np.ndarray] | None = None,
    auth_database_url: str | None = None,
    jwt_secret: str | None = None,
    jwt_ttl_seconds: int = 3600,
) -> FastAPI:
    """Create the API, optionally injecting components for isolated tests."""
    upload_limit = (
        _max_upload_size_from_environment()
        if max_upload_size_bytes is None
        else max_upload_size_bytes
    )
    if isinstance(upload_limit, bool) or not isinstance(upload_limit, int) or upload_limit <= 0:
        raise ValueError("max_upload_size_bytes must be a positive integer")

    app = FastAPI(title="Local RAG Assistant API", version="1.0.0")
    database_url = auth_database_url or os.getenv("AUTH_DATABASE_URL")
    if not database_url:
        database_path = Path(__file__).resolve().parent / "data" / "auth.sqlite3"
        database_path.parent.mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{database_path.as_posix()}"
    engine_options = {"pool_pre_ping": True}
    if database_url.startswith("sqlite:"):
        engine_options["connect_args"] = {"check_same_thread": False}
        if database_url.endswith(":memory:"):
            engine_options["poolclass"] = StaticPool
        elif database_url.startswith("sqlite:///./"):
            Path(database_url.removeprefix("sqlite:///./")).parent.mkdir(parents=True, exist_ok=True)
    auth_engine = create_engine(database_url, **engine_options)
    AuthBase.metadata.create_all(auth_engine)
    secret = jwt_secret or os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(48)
    if len(secret.encode("utf-8")) < 32:
        raise ValueError("JWT_SECRET_KEY must contain at least 32 bytes")
    if isinstance(jwt_ttl_seconds, bool) or not isinstance(jwt_ttl_seconds, int) or jwt_ttl_seconds <= 0:
        raise ValueError("jwt_ttl_seconds must be a positive integer")
    app.state.auth_engine = auth_engine
    app.state.auth_session_factory = sessionmaker(bind=auth_engine, expire_on_commit=False)
    app.state.jwt_secret = secret
    app.state.jwt_ttl_seconds = jwt_ttl_seconds
    app.state.max_upload_size_bytes = upload_limit
    app.state.vector_store = vector_store
    app.state.rag_pipeline = rag_pipeline
    app.state.page_extractor = page_extractor or extract_pdf_pages
    app.state.page_chunker = page_chunker or split_pages
    app.state.text_embedder = text_embedder or embed_texts
    app.state.resources_lock = threading.RLock()
    cors_origins = [
        origin.strip()
        for origin in os.getenv(
            "RAG_CORS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173"
        ).split(",")
        if origin.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.include_router(auth_router)

    def get_vector_store() -> Any:
        with app.state.resources_lock:
            if app.state.vector_store is None:
                app.state.vector_store = ChromaVectorStore()
            return app.state.vector_store

    def get_rag_pipeline() -> Any:
        with app.state.resources_lock:
            if app.state.rag_pipeline is None:
                store = get_vector_store()
                app.state.rag_pipeline = RAGPipeline(
                    RetrievalPipeline(SemanticSearch(store)),
                    # Constructing the SDK client does not load or run the model.
                    OllamaLLM(),
                )
            return app.state.rag_pipeline

    def process_pdf(data: bytes, filename: str, owner_id: str, document_id: str) -> UploadResponse:
        pages = app.state.page_extractor(data)
        chunks = app.state.page_chunker(pages)
        if not chunks:
            raise PDFExtractionError(
                "This PDF contains no extractable text to index."
            )
        sourced_chunks = [
            TextChunk(
                text=chunk.text,
                metadata={
                    **chunk.metadata,
                    "document_name": filename,
                    "user_id": owner_id,
                    "document_id": document_id,
                },
            )
            for chunk in chunks
        ]
        vectors = app.state.text_embedder([chunk.text for chunk in sourced_chunks])
        ids = get_vector_store().add_chunks(sourced_chunks, vectors)
        return UploadResponse(
            document_id=document_id,
            filename=filename,
            page_count=len(pages),
            chunk_count=len(sourced_chunks),
            chunk_ids=ids,
            message="PDF text was extracted, embedded, and indexed.",
        )

    def answer_question(question: str, top_k: int, owner_id: str) -> RAGResponse:
        return get_rag_pipeline().answer(
            question, top_k=top_k, where={"user_id": owner_id}
        )

    @app.get("/health")
    async def health_check() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/documents/upload", response_model=UploadResponse, status_code=201)
    async def upload_document(
        file: UploadFile = File(...),
        context: AuthContext = Depends(current_user),
    ) -> UploadResponse:
        filename = _safe_filename(file.filename)
        if not filename.lower().endswith(".pdf"):
            await file.close()
            raise HTTPException(status_code=415, detail="Only PDF files are accepted")
        if file.content_type and file.content_type.lower() not in ALLOWED_PDF_CONTENT_TYPES:
            await file.close()
            raise HTTPException(status_code=415, detail="The uploaded file must be a PDF")

        try:
            data = await file.read(app.state.max_upload_size_bytes + 1)
        finally:
            await file.close()
        if len(data) > app.state.max_upload_size_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"PDF exceeds the {app.state.max_upload_size_bytes}-byte upload limit",
            )
        if b"%PDF-" not in data[:1024]:
            raise HTTPException(status_code=415, detail="The uploaded file is not a valid PDF")

        try:
            document_id = str(uuid4())
            return await run_in_threadpool(
                process_pdf, data, filename, context.user.id, document_id
            )
        except PDFExtractionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except EmbeddingModelError as exc:
            raise HTTPException(status_code=503, detail=f"Embedding model unavailable: {exc}") from exc
        except VectorStoreInputError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except VectorStoreError as exc:
            raise HTTPException(status_code=503, detail=f"Vector storage unavailable: {exc}") from exc
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=500, detail="PDF processing failed") from exc

    @app.delete("/documents/{document_id}", response_model=DeleteDocumentResponse)
    async def delete_document(
        document_id: str,
        context: AuthContext = Depends(current_user),
    ) -> DeleteDocumentResponse:
        try:
            deleted_chunks = await run_in_threadpool(
                get_vector_store().delete_chunks,
                where={
                    "$and": [
                        {"user_id": context.user.id},
                        {"document_id": document_id},
                    ]
                },
            )
        except VectorStoreError as exc:
            raise HTTPException(status_code=503, detail=f"Vector storage unavailable: {exc}") from exc
        if deleted_chunks == 0:
            raise HTTPException(status_code=404, detail="Document not found")
        return DeleteDocumentResponse(
            document_id=document_id,
            deleted_chunks=deleted_chunks,
        )

    @app.post("/ask", response_model=AskResponse)
    async def ask_question(
        request: AskRequest,
        context: AuthContext = Depends(current_user),
    ) -> AskResponse:
        try:
            result = await run_in_threadpool(
                answer_question,
                request.question,
                request.top_k,
                context.user.id,
            )
        except RAGInputError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RAGTimeoutError as exc:
            raise HTTPException(status_code=504, detail=str(exc)) from exc
        except RAGRetrievalError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except RAGGenerationError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="Question processing failed") from exc

        return AskResponse(
            question=result.question,
            answer=result.answer,
            sources=[SourceResponse(**source.__dict__) for source in result.sources],
        )

    @app.post("/ask/stream")
    async def ask_question_stream(
        request: AskRequest,
        context: AuthContext = Depends(current_user),
    ) -> StreamingResponse:
        pipeline = get_rag_pipeline()

        def events():
            try:
                for event in pipeline.stream_answer(
                    request.question,
                    top_k=request.top_k,
                    where={"user_id": context.user.id},
                ):
                    if event.get("type") == "sources":
                        for source in event.get("sources", []):
                            source.get("metadata", {}).pop("user_id", None)
                    yield json.dumps(event, ensure_ascii=False, default=str) + "\n"
            except RAGTimeoutError as exc:
                yield json.dumps({"type": "error", "message": str(exc)}) + "\n"
            except RAGInputError as exc:
                yield json.dumps({"type": "error", "message": str(exc)}) + "\n"
            except RAGRetrievalError as exc:
                yield json.dumps({"type": "error", "message": str(exc)}) + "\n"
            except RAGGenerationError as exc:
                yield json.dumps({"type": "error", "message": str(exc)}) + "\n"
            except Exception:
                yield json.dumps(
                    {"type": "error", "message": "Streaming response failed unexpectedly."}
                ) + "\n"

        return StreamingResponse(events(), media_type="application/x-ndjson")

    return app


app = create_app()

