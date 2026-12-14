"""Similarity search and retrieval API endpoint."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StrictInt

from backend.app.core.config import get_settings
from backend.app.services.embeddings import EmbeddingServiceError
from backend.app.services.retrieval import RetrievalError, retrieve_relevant_chunks


router = APIRouter(prefix="/api/retrieval", tags=["retrieval"])


class RetrievalSearchRequest(BaseModel):
    """Request payload for similarity search over the active document."""

    question: str
    document_id: str
    top_k: StrictInt | None = None


@router.post("/search")
async def search_document_chunks(
    request: Request,
    payload: RetrievalSearchRequest,
) -> dict:
    """Embed question via Ollama and return top-k chunks ranked by cosine similarity."""
    settings = get_settings()
    active_doc = request.app.state.document_store.get_current()

    try:
        return await retrieve_relevant_chunks(
            question=payload.question,
            document_id=payload.document_id,
            document=active_doc,
            settings=settings,
            top_k=payload.top_k,
        )
    except (RetrievalError, EmbeddingServiceError) as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        ) from exc
