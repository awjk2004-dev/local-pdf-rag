"""In-memory single-document store for extracted pages, chunks, and embeddings."""

from dataclasses import dataclass
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class ExtractedPage:
    """Extracted text for a single 1-based PDF page."""

    page_number: int
    text: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize page payload for API responses."""
        return {
            "page_number": self.page_number,
            "text": self.text,
        }


@dataclass(frozen=True)
class DocumentChunk:
    """In-memory text chunk bound to its original PDF page and embedding vector."""

    chunk_index: int
    page_number: int
    text: str
    estimated_tokens: int
    embedding: tuple[float, ...]
    section: str = ""


@dataclass(frozen=True)
class StoredDocument:
    """In-memory representation of the currently active PDF document."""

    document_id: str
    filename: str
    size_bytes: int
    page_count: int
    pages: tuple[ExtractedPage, ...]
    chunks: tuple[DocumentChunk, ...] = ()
    embedding_model: str = ""
    content_hash: str = ""
    pipeline_signature: str = ""

    def to_metadata(self) -> dict[str, Any]:
        """Return safe metadata without exposing extracted text or vectors."""
        return {
            "document_id": self.document_id,
            "filename": self.filename,
            "size_bytes": self.size_bytes,
            "page_count": self.page_count,
            "extracted_page_count": len(self.pages),
            "chunk_count": len(self.chunks),
        }

    def to_upload_response(self) -> dict[str, Any]:
        """Return the upload response payload preserving Phase 2 fields."""
        return {
            "document_id": self.document_id,
            "filename": self.filename,
            "size_bytes": self.size_bytes,
            "page_count": self.page_count,
            "chunk_count": len(self.chunks),
            "embedding_model": self.embedding_model,
            "token_count_is_approximate": True,
            "pages": [page.to_dict() for page in self.pages],
        }


class DocumentStore:
    """Thread-safe in-memory store holding at most one active document."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._current: StoredDocument | None = None

    def set_current(self, document: StoredDocument) -> StoredDocument | None:
        """Replace the active document and return the previous one if any."""
        with self._lock:
            previous = self._current
            self._current = document
            return previous

    def get_current(self) -> StoredDocument | None:
        """Return the active document, or None if no document is loaded."""
        with self._lock:
            return self._current

    def get_current_metadata(self) -> dict[str, Any] | None:
        """Return active document metadata without text/vectors, or None if empty."""
        with self._lock:
            if self._current is None:
                return None
            return self._current.to_metadata()

    def clear_current(self) -> StoredDocument | None:
        """Remove the active document, its chunks, and vectors from memory."""
        with self._lock:
            previous = self._current
            self._current = None
            return previous
