"""Document upload, chunking, local embedding, and deletion API endpoints."""

from dataclasses import replace

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import get_settings
from backend.app.services.chunker import chunk_document_pages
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
        )
        for chunk, vector in zip(text_chunks, vectors, strict=True)
    )

    stored_doc = replace(
        extracted_doc,
        chunks=embedded_chunks,
        embedding_model=settings.embedding_model,
    )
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
