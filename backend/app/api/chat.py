"""Grounded question-answering API endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StrictInt
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import get_settings
from backend.app.services.answer_generator import (
    AnswerGenerationError,
    generate_grounded_answer,
    resolve_response_language,
)
from backend.app.services.chat_history import (
    ChatHistoryError,
    ChatHistoryStore,
    SourceSnapshot,
    StoredMessage,
)
from backend.app.services.embeddings import EmbeddingServiceError
from backend.app.services.retrieval import RetrievalError


router = APIRouter(prefix="/api/chat", tags=["chat"])

# Keep recent context small and bounded for local CPU/RAM constraints.
MAX_HISTORY_TURNS = 5
MAX_HISTORY_MESSAGES = MAX_HISTORY_TURNS * 2


class ChatAskRequest(BaseModel):
    """Request payload for asking a grounded question about the active PDF."""

    question: str
    document_id: str
    top_k: StrictInt | None = None
    language: str | None = None
    conversation_id: str | None = None


def _get_chat_history(request: Request) -> ChatHistoryStore | None:
    return getattr(request.app.state, "chat_history", None)


def _history_error(exc: ChatHistoryError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={
            "error_code": exc.error_code,
            "message": exc.message,
        },
    )


def _answer_error(exc: Exception) -> HTTPException:
    if isinstance(exc, (RetrievalError, EmbeddingServiceError, AnswerGenerationError)):
        return HTTPException(
            status_code=exc.status_code,
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        )
    return HTTPException(
        status_code=500,
        detail={
            "error_code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred while answering the question.",
        },
    )


def _is_validation_error(exc: Exception) -> bool:
    return isinstance(exc, (RetrievalError, EmbeddingServiceError, AnswerGenerationError)) and (
        400 <= exc.status_code < 500
    )


def _build_history_payload(
    messages: list[StoredMessage],
    *,
    exclude_message_ids: set[str],
) -> list[dict[str, str]]:
    """Select recent completed turns as passive context for follow-ups."""
    selected: list[dict[str, str]] = []
    for message in messages:
        if message.message_id in exclude_message_ids:
            continue
        if message.role not in ("user", "assistant"):
            continue
        content = (message.content or "").strip()
        if not content:
            continue
        # Only completed assistant messages are safe/meaningful context.
        if message.role == "assistant" and message.status not in (
            "answered",
            "insufficient_information",
        ):
            continue
        selected.append({"role": message.role, "content": content})

    return selected[-MAX_HISTORY_MESSAGES:]


def _sources_from_result(
    result: dict[str, Any],
    *,
    fallback_document_id: str,
    fallback_filename: str,
) -> list[SourceSnapshot]:
    sources: list[SourceSnapshot] = []
    for source in result.get("sources", []) or []:
        sources.append(
            SourceSnapshot(
                document_id=str(
                    source.get("document_id")
                    or result.get("retrieval", {}).get("document_id")
                    or fallback_document_id
                ),
                filename=str(
                    source.get("filename")
                    or result.get("retrieval", {}).get("filename")
                    or fallback_filename
                ),
                chunk_index=int(source["chunk_index"]),
                page_number=int(source["page_number"]),
                excerpt=str(source.get("excerpt") or ""),
                similarity_score=float(source.get("similarity_score") or 0.0),
                section=str(source.get("section") or ""),
            )
        )
    return sources


async def _fail_pending_message(
    store: ChatHistoryStore | None,
    message: StoredMessage | None,
    *,
    error_code: str,
) -> None:
    if store is None or message is None:
        return
    try:
        await run_in_threadpool(
            store.fail_message,
            message.message_id,
            error_code=error_code,
            content="",
        )
    except ChatHistoryError:
        # Best effort: do not mask the original error with a history error.
        return


@router.post("/ask")
async def ask_question(
    request: Request,
    payload: ChatAskRequest,
) -> dict:
    """Retrieve matching chunks and generate a grounded answer via local Ollama."""
    settings = get_settings()
    active_doc = request.app.state.document_store.get_current()
    chat_history = _get_chat_history(request)

    conversation_id = (payload.conversation_id or "").strip() or None
    if conversation_id and chat_history is None:
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "CHAT_HISTORY_UNAVAILABLE",
                "message": "Chat history storage is not configured.",
            },
        )

    conversation_history: list[dict[str, str]] = []
    pending_user: StoredMessage | None = None
    pending_assistant: StoredMessage | None = None

    if conversation_id and chat_history is not None:
        # Validate request inputs before persisting a turn, so bad requests do
        # not create orphan user/assistant records.
        try:
            resolve_response_language(payload.question, payload.language)
        except AnswerGenerationError as exc:
            raise _answer_error(exc) from exc
        if not (payload.question or "").strip():
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "EMPTY_QUESTION",
                    "message": "Question must not be empty.",
                },
            )

        try:
            detail = await run_in_threadpool(chat_history.get_conversation, conversation_id)
        except ChatHistoryError as exc:
            raise _history_error(exc) from exc

        if payload.document_id.strip() != detail.conversation.document_id:
            raise HTTPException(
                status_code=409,
                detail={
                    "error_code": "CONVERSATION_DOCUMENT_MISMATCH",
                    "message": (
                        "The conversation belongs to a different document than the one "
                        "provided in the request."
                    ),
                },
            )

        try:
            pending_user, pending_assistant = await run_in_threadpool(
                chat_history.start_turn,
                conversation_id,
                payload.question,
            )
        except ChatHistoryError as exc:
            raise _history_error(exc) from exc

        conversation_history = _build_history_payload(
            list(detail.messages),
            exclude_message_ids={pending_user.message_id, pending_assistant.message_id},
        )

    try:
        result = await generate_grounded_answer(
            question=payload.question,
            document_id=payload.document_id,
            document=active_doc,
            settings=settings,
            top_k=payload.top_k,
            language=payload.language,
            conversation_history=conversation_history or None,
        )
    except Exception as exc:
        # Any failure after a turn was started must not leave pending behind.
        await _fail_pending_message(
            chat_history,
            pending_assistant,
            error_code=getattr(exc, "error_code", "GENERATION_FAILED"),
        )
        raise _answer_error(exc) from exc

    if pending_assistant is not None and chat_history is not None:
        retrieval = result.get("retrieval") or {}
        sources = _sources_from_result(
            result,
            fallback_document_id=str(retrieval.get("document_id") or payload.document_id),
            fallback_filename=str(retrieval.get("filename") or ""),
        )
        try:
            await run_in_threadpool(
                chat_history.complete_message,
                pending_assistant.message_id,
                content=str(result.get("answer") or ""),
                status=str(result.get("status") or "answered"),
                language=result.get("language"),
                model=result.get("model"),
                retrieval_meta=retrieval,
                sources=sources,
            )
        except ChatHistoryError as exc:
            await _fail_pending_message(
                chat_history,
                pending_assistant,
                error_code="HISTORY_SAVE_FAILED",
            )
            raise _history_error(exc) from exc

    if conversation_id:
        result["conversation_id"] = conversation_id
    return result
