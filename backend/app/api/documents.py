"""Document upload, chunking, local embedding, and deletion API endpoints."""

from dataclasses import replace

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import get_settings
from backend.app.services.chat_history import ChatHistoryError
from backend.app.services.chunker import chunk_document_pages, estimate_tokens
from backend.app.services.document_identity import (
    build_pipeline_signature,
    compute_content_hash,
    compute_document_id,
)
from backend.app.services.document_store import DocumentChunk, DocumentStore
from backend.app.services.embeddings import EmbeddingServiceError, generate_embeddings
from backend.app.services.pdf_extractor import (
    PdfValidationError,
    extract_pdf_document,
    validate_filename_extension,
)


router = APIRouter(prefix="/api/documents", tags=["documents"])

_READ_CHUNK_BYTES = 64 * 1024


def _get_store(request: Request) -> DocumentStore:
    """Retrieve the in-memory document store attached to the app."""
    return request.app.state.document_store


def _is_header_line(line: str) -> bool:
    """True for short, punctuation-free lines that can form a document header."""
    return (
        0 < len(line.split()) <= 5
        and estimate_tokens(line) <= 10
        and not line.endswith((".", "!", "?", "؟", "؛"))
        and ":" not in line
    )


def _document_context(filename: str, pages) -> str:
    """Light retrieval context for the first chunk: extracted header if clear,
    otherwise the filename title. Never replaces extracted text."""
    if pages:
        lines = [line.strip() for line in pages[0].text.splitlines() if line.strip()]
        if len(lines) >= 2 and _is_header_line(lines[0]) and _is_header_line(lines[1]):
            return " — ".join((lines[0], lines[1]))[:120]
    stem = filename[:-4] if filename.lower().endswith(".pdf") else filename
    title = " ".join(stem.replace("_", " ").replace("-", " ").split())
    return title[:120]


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    """Read UploadFile bytes up to max_bytes + 1 to enforce size limits safely."""
    chunks: list[bytes] = []
    total_read = 0

    while True:
        chunk = await upload.read(_READ_CHUNK_BYTES)
        if not chunk:
            break
        total_read += len(chunk)
        if total_read > max_bytes:
            max_mb = max_bytes // (1024 * 1024)
            raise PdfValidationError(
                status_code=413,
                error_code="FILE_TOO_LARGE",
                message=f"PDF file exceeds the maximum allowed size of {max_mb} MB.",
            )
        chunks.append(chunk)

    return b"".join(chunks)


@router.post("/upload")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
) -> dict:
    """Validate, extract pages, chunk, embed via Ollama, and store in memory."""
    settings = get_settings()
    store = _get_store(request)

    try:
        filename = validate_filename_extension(file.filename)
        raw_bytes = await _read_upload_bounded(file, settings.max_upload_bytes)
        content_hash = compute_content_hash(raw_bytes)
        pipeline_signature = build_pipeline_signature(settings)
        extracted_doc = await run_in_threadpool(
            extract_pdf_document,
            filename=filename,
            raw_bytes=raw_bytes,
            max_upload_bytes=settings.max_upload_bytes,
            max_pdf_pages=settings.max_pdf_pages,
        )
        text_chunks = await run_in_threadpool(
            chunk_document_pages,
            extracted_doc.pages,
            target_tokens=settings.chunk_target_tokens,
            overlap_tokens=settings.chunk_overlap_tokens,
            document_context=_document_context(filename, extracted_doc.pages),
        )
        vectors = await generate_embeddings(
            [chunk.text for chunk in text_chunks],
            settings,
        )
    except PdfValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        ) from exc
    except EmbeddingServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        ) from exc
    finally:
        await file.close()

    embedded_chunks = tuple(
        DocumentChunk(
            chunk_index=chunk.chunk_index,
            page_number=chunk.page_number,
            text=chunk.text,
            estimated_tokens=chunk.estimated_tokens,
            embedding=vector,
            section=chunk.section,
        )
        for chunk, vector in zip(text_chunks, vectors, strict=True)
    )

    stored_doc = replace(
        extracted_doc,
        chunks=embedded_chunks,
        embedding_model=settings.embedding_model,
        content_hash=content_hash,
        pipeline_signature=pipeline_signature,
    )

    try:
        canonical_document_id = await run_in_threadpool(
            request.app.state.chat_history.register_document,
            content_hash=content_hash,
            pipeline_signature=pipeline_signature,
            filename=stored_doc.filename,
            size_bytes=stored_doc.size_bytes,
            page_count=stored_doc.page_count,
            chunk_count=len(stored_doc.chunks),
            embedding_model=stored_doc.embedding_model,
            document_id=compute_document_id(content_hash, pipeline_signature),
        )
    except ChatHistoryError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        ) from exc

    stored_doc = replace(stored_doc, document_id=canonical_document_id)
    store.set_current(stored_doc)
    return stored_doc.to_upload_response()


@router.delete("/current")
async def delete_current_document(request: Request) -> dict:
    """Clear the currently active document, chunks, and vectors from memory."""
    store = _get_store(request)
    removed = store.clear_current()
    return {
        "status": "cleared",
        "removed_document_id": removed.document_id if removed else None,
        "removed_filename": removed.filename if removed else None,
    }
