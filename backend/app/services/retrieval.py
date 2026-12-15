"""In-memory cosine-similarity retrieval over embedded PDF chunks."""

from dataclasses import dataclass
import math
from typing import Any, Sequence

import httpx

from backend.app.core.config import Settings
from backend.app.services.document_store import DocumentChunk, StoredDocument
from backend.app.services.embeddings import generate_embeddings


class RetrievalError(Exception):
    """Structured error raised during retrieval validation or vector scoring."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


@dataclass(frozen=True)
class RetrievedChunk:
    """Single ranked retrieval hit without exposing raw embedding vectors."""

    chunk_index: int
    page_number: int
    text: str
    similarity_score: float
    section: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize retrieved chunk for API responses."""
        return {
            "chunk_index": self.chunk_index,
            "page_number": self.page_number,
            "text": self.text,
            "similarity_score": round(self.similarity_score, 6),
            "section": self.section,
        }


def _validate_vector(vector: Sequence[float], label: str) -> list[float]:
    """Ensure vector is non-empty and contains only finite numeric values."""
    if not vector:
        raise ValueError(f"{label} embedding vector is empty.")
    cleaned: list[float] = []
    for val in vector:
        num = float(val)
        if not math.isfinite(num):
            raise ValueError(f"{label} embedding vector contains non-finite values.")
        cleaned.append(num)
    return cleaned


def normalize_vector(vector: Sequence[float], label: str = "Vector") -> tuple[float, ...]:
    """Return L2-normalized vector, handling zero-norm vectors safely."""
    cleaned = _validate_vector(vector, label)
    norm = math.sqrt(sum(v * v for v in cleaned))
    if norm == 0.0:
        return tuple(0.0 for _ in cleaned)
    return tuple(v / norm for v in cleaned)


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity between two equal-length vectors safely."""
    clean_a = _validate_vector(vec_a, "Query")
    clean_b = _validate_vector(vec_b, "Chunk")

    if len(clean_a) != len(clean_b):
        raise ValueError(
            f"Embedding dimension mismatch: query has {len(clean_a)} dimensions, "
            f"chunk has {len(clean_b)} dimensions."
        )

    norm_a = math.sqrt(sum(a * a for a in clean_a))
    norm_b = math.sqrt(sum(b * b for b in clean_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    dot = sum(a * b for a, b in zip(clean_a, clean_b))
    score = dot / (norm_a * norm_b)
    return max(-1.0, min(1.0, score))


def score_chunks(
    question_vector: Sequence[float],
    chunks: Sequence[DocumentChunk],
    top_k: int,
) -> list[RetrievedChunk]:
    """Score and rank stored chunks against a question embedding vector."""
    try:
        normalized_query = normalize_vector(question_vector, label="Query")
    except ValueError as exc:
        raise RetrievalError(
            status_code=502,
            error_code="INVALID_EMBEDDING_VECTOR",
            message=str(exc),
        ) from exc

    query_is_zero = all(v == 0.0 for v in normalized_query)
    scored: list[RetrievedChunk] = []

    for chunk in chunks:
        try:
            normalized_chunk = normalize_vector(chunk.embedding, label="Chunk")
        except ValueError as exc:
            raise RetrievalError(
                status_code=422,
                error_code="INVALID_STORED_VECTOR",
                message=f"Chunk {chunk.chunk_index} has an invalid vector: {exc}",
            ) from exc

        if len(normalized_chunk) != len(normalized_query):
            raise RetrievalError(
                status_code=422,
                error_code="EMBEDDING_DIMENSION_MISMATCH",
                message=(
                    f"Embedding dimension mismatch on chunk {chunk.chunk_index}: "
                    f"expected {len(normalized_query)}, got {len(normalized_chunk)}."
                ),
            )

        if query_is_zero or all(v == 0.0 for v in normalized_chunk):
            similarity = 0.0
        else:
            dot = sum(a * b for a, b in zip(normalized_query, normalized_chunk))
            similarity = max(-1.0, min(1.0, dot))

        scored.append(
            RetrievedChunk(
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                text=chunk.text,
                similarity_score=similarity,
                section=getattr(chunk, "section", "") or "",
            )
        )

    scored.sort(key=lambda item: (-item.similarity_score, item.chunk_index))
    return scored[:top_k]


def _contains_arabic(text: str) -> bool:
    """Return True if text contains any Arabic Unicode character."""
    for ch in text:
        code = ord(ch)
        if (
            0x0600 <= code <= 0x06FF
            or 0x0750 <= code <= 0x077F
            or 0x08A0 <= code <= 0x08FF
            or 0xFB50 <= code <= 0xFDFF
            or 0xFE70 <= code <= 0xFEFF
        ):
            return True
    return False


def _build_query_embed_text(question: str, settings: Settings) -> str:
    """Text actually embedded for a query.

    Arabic queries get the configured Qwen3 instruction prefix (measured to
    raise Arabic cosine scores); English/other queries are embedded bare,
    exactly as before. The original question is still echoed in responses.
    """
    cleaned = question.strip()
    instruction = (getattr(settings, "arabic_query_instruction", "") or "").strip()
    if instruction and _contains_arabic(cleaned):
        separator = "" if instruction.endswith((" ", "\n")) else " "
        return f"{instruction}{separator}{cleaned}"
    return cleaned


async def retrieve_relevant_chunks(
    *,
    question: str,
    document_id: str,
    document: StoredDocument | None,
    settings: Settings,
    top_k: int | None = None,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Embed question via Ollama and return top-k matching document chunks."""
    cleaned_question = question.strip()
    if not cleaned_question:
        raise RetrievalError(
            status_code=400,
            error_code="EMPTY_QUESTION",
            message="Question must not be empty.",
        )

    effective_top_k = settings.default_retrieval_top_k if top_k is None else top_k
    if (
        isinstance(effective_top_k, bool)
        or not isinstance(effective_top_k, int)
        or effective_top_k < 1
        or effective_top_k > settings.max_retrieval_top_k
    ):
        raise RetrievalError(
            status_code=400,
            error_code="INVALID_TOP_K",
            message=f"top_k must be an integer between 1 and {settings.max_retrieval_top_k}.",
        )

    if document is None:
        raise RetrievalError(
            status_code=404,
            error_code="NO_ACTIVE_DOCUMENT",
            message="No active PDF document is currently loaded in memory.",
        )

    cleaned_doc_id = document_id.strip()
    if not cleaned_doc_id:
        raise RetrievalError(
            status_code=400,
            error_code="INVALID_DOCUMENT_ID",
            message="document_id must not be empty.",
        )

    if cleaned_doc_id != document.document_id:
        raise RetrievalError(
            status_code=404,
            error_code="DOCUMENT_NOT_FOUND",
            message=f"Document '{cleaned_doc_id}' is not the currently active document.",
        )

    if not document.chunks:
        raise RetrievalError(
            status_code=400,
            error_code="NO_DOCUMENT_CHUNKS",
            message="The active document has no indexed chunks available for retrieval.",
        )

    vectors = await generate_embeddings(
        [_build_query_embed_text(cleaned_question, settings)], settings, client=client
    )
    if len(vectors) != 1:
        raise RetrievalError(
            status_code=502,
            error_code="INVALID_EMBEDDING_RESPONSE",
            message="Expected exactly one embedding vector for the question.",
        )

    top_results = score_chunks(vectors[0], document.chunks, top_k=effective_top_k)

    return {
        "question": question,
        "document_id": document.document_id,
        "filename": document.filename,
        "top_k": effective_top_k,
        "total_chunks_searched": len(document.chunks),
        "embedding_model": settings.embedding_model,
        "results": [item.to_dict() for item in top_results],
    }
