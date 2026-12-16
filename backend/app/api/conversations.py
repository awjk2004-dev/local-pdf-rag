"""Conversation history API endpoints.

These endpoints manage persisted conversation metadata and history. They do not
load PDFs, chunks, or vectors, and they do not perform retrieval or generation.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from backend.app.services.chat_history import (
    ChatHistoryError,
    ChatHistoryStore,
    ConversationDetail,
    ConversationRecord,
    ConversationSummary,
    StoredMessage,
    StoredSource,
)


router = APIRouter(prefix="/api/conversations", tags=["conversations"])


class CreateConversationRequest(BaseModel):
    """Request payload for creating a conversation bound to a document."""

    document_id: str
    title: str | None = None


def _get_store(request: Request) -> ChatHistoryStore:
    store = getattr(request.app.state, "chat_history", None)
    if store is None:
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "CHAT_HISTORY_UNAVAILABLE",
                "message": "Chat history storage is not configured.",
            },
        )
    return store


def _raise_history_error(exc: ChatHistoryError) -> None:
    raise HTTPException(
        status_code=exc.status_code,
        detail={
            "error_code": exc.error_code,
            "message": exc.message,
        },
    ) from exc


def _conversation_response(record: ConversationRecord) -> dict[str, Any]:
    return {
        "conversation_id": record.conversation_id,
        "document_id": record.document_id,
        "title": record.title,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
    }


def _summary_response(item: ConversationSummary) -> dict[str, Any]:
    return {
        "conversation_id": item.conversation_id,
        "document_id": item.document_id,
        "document_filename": item.document_filename,
        "title": item.title,
        "message_count": item.message_count,
        "last_message_preview": item.last_message_preview,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def _source_response(source: StoredSource) -> dict[str, Any]:
    return {
        "source_index": source.source_index,
        "document_id": source.document_id,
        "filename": source.filename,
        "chunk_index": source.chunk_index,
        "page_number": source.page_number,
        "excerpt": source.excerpt,
        "similarity_score": source.similarity_score,
        "section": source.section,
    }


def _message_response(message: StoredMessage) -> dict[str, Any]:
    return {
        "message_id": message.message_id,
        "conversation_id": message.conversation_id,
        "turn_index": message.turn_index,
        "role": message.role,
        "content": message.content,
        "status": message.status,
        "language": message.language,
        "model": message.model,
        "error_code": message.error_code,
        "retrieval": message.retrieval,
        "created_at": message.created_at,
        "updated_at": message.updated_at,
        "sources": [_source_response(source) for source in message.sources],
    }


def _detail_response(detail: ConversationDetail) -> dict[str, Any]:
    return {
        "conversation": _conversation_response(detail.conversation),
        "document": {
            "document_id": detail.document.document_id,
            "filename": detail.document.filename,
            "content_hash": detail.document.content_hash,
            "pipeline_signature": detail.document.pipeline_signature,
            "size_bytes": detail.document.size_bytes,
            "page_count": detail.document.page_count,
            "chunk_count": detail.document.chunk_count,
            "embedding_model": detail.document.embedding_model,
            "created_at": detail.document.created_at,
            "last_seen_at": detail.document.last_seen_at,
        },
        "messages": [_message_response(message) for message in detail.messages],
    }


@router.post("")
async def create_conversation(
    request: Request,
    payload: CreateConversationRequest,
) -> dict[str, Any]:
    """Create a conversation for a registered document."""
    store = _get_store(request)
    try:
        created = await run_in_threadpool(
            store.create_conversation,
            payload.document_id,
            title=payload.title,
        )
    except ChatHistoryError as exc:
        _raise_history_error(exc)
    return {"conversation": _conversation_response(created)}


@router.get("")
async def list_conversations(
    request: Request,
    document_id: str | None = Query(default=None),
    limit: int = Query(default=50),
    offset: int = Query(default=0),
) -> dict[str, Any]:
    """List conversations ordered by most recent update."""
    store = _get_store(request)
    try:
        total = await run_in_threadpool(
            store.count_conversations,
            document_id=document_id,
            include_empty=True,
        )
        items = await run_in_threadpool(
            store.list_conversations,
            document_id=document_id,
            limit=limit,
            offset=offset,
            include_empty=True,
        )
    except ChatHistoryError as exc:
        _raise_history_error(exc)

    return {
        "items": [_summary_response(item) for item in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{conversation_id}")
async def get_conversation(
    request: Request,
    conversation_id: str,
) -> dict[str, Any]:
    """Return a conversation and its ordered messages."""
    store = _get_store(request)
    try:
        detail = await run_in_threadpool(store.get_conversation, conversation_id)
    except ChatHistoryError as exc:
        _raise_history_error(exc)
    return _detail_response(detail)


@router.delete("/{conversation_id}")
async def delete_conversation(
    request: Request,
    conversation_id: str,
) -> dict[str, Any]:
    """Delete a conversation and cascade its messages and sources."""
    store = _get_store(request)
    try:
        deleted = await run_in_threadpool(store.delete_conversation, conversation_id)
        if not deleted:
            _raise_history_error(
                ChatHistoryError(
                    status_code=404,
                    error_code="CONVERSATION_NOT_FOUND",
                    message=f"Conversation '{conversation_id}' was not found.",
                )
            )
    except ChatHistoryError as exc:
        _raise_history_error(exc)
    return {
        "status": "deleted",
        "conversation_id": conversation_id,
    }
