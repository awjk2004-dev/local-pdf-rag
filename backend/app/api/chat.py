"""Grounded question-answering API endpoint."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StrictInt

from backend.app.core.config import get_settings
from backend.app.services.answer_generator import (
    AnswerGenerationError,
    generate_grounded_answer,
)
from backend.app.services.embeddings import EmbeddingServiceError
from backend.app.services.retrieval import RetrievalError


router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatAskRequest(BaseModel):
    """Request payload for asking a grounded question about the active PDF."""

    question: str
    document_id: str
    top_k: StrictInt | None = None
    language: str | None = None


@router.post("/ask")
async def ask_question(
    request: Request,
    payload: ChatAskRequest,
) -> dict:
    """Retrieve matching chunks and generate a grounded answer via local Ollama."""
    settings = get_settings()
    active_doc = request.app.state.document_store.get_current()

    try:
        return await generate_grounded_answer(
            question=payload.question,
            document_id=payload.document_id,
            document=active_doc,
            settings=settings,
            top_k=payload.top_k,
            language=payload.language,
        )
    except (RetrievalError, EmbeddingServiceError, AnswerGenerationError) as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        ) from exc
