"""Persistent SQLite storage for document identity and chat history.

The store persists document metadata (never PDF bytes, chunks, or vectors),
conversations, messages, and citation snapshots. It uses only the Python
standard library's ``sqlite3`` module and opens a short-lived connection per
operation so it can be called safely from FastAPI's threadpool.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import Any, Iterator, Mapping, Sequence
import uuid


SCHEMA_VERSION = 1
DEFAULT_LIST_LIMIT = 50
MAX_LIST_LIMIT = 200

_COMPLETED_ASSISTANT_STATUSES = ("answered", "insufficient_information")


class ChatHistoryError(Exception):
    """Structured error raised by the chat history store."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


@dataclass(frozen=True)
class DocumentRecord:
    """Persisted metadata for one processed document version."""

    document_id: str
    content_hash: str
    pipeline_signature: str
    filename: str
    size_bytes: int
    page_count: int
    chunk_count: int
    embedding_model: str
    created_at: str
    last_seen_at: str


@dataclass(frozen=True)
class ConversationRecord:
    """A conversation bound to one document version."""

    conversation_id: str
    document_id: str
    title: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SourceSnapshot:
    """Citation data captured at answer time, independent of the live document."""

    document_id: str
    filename: str
    chunk_index: int
    page_number: int
    excerpt: str
    similarity_score: float
    section: str = ""


@dataclass(frozen=True)
class StoredSource(SourceSnapshot):
    """A persisted source with its display order."""

    source_index: int = 0


@dataclass(frozen=True)
class StoredMessage:
    """A persisted user question or assistant response."""

    message_id: str
    conversation_id: str
    turn_index: int
    role: str
    content: str
    status: str | None
    language: str | None
    model: str | None
    error_code: str | None
    retrieval: dict[str, Any] | None
    created_at: str
    updated_at: str
    sources: tuple[StoredSource, ...] = ()


@dataclass(frozen=True)
class ConversationSummary:
    """Conversation metadata for history lists."""

    conversation_id: str
    document_id: str
    document_filename: str
    title: str | None
    message_count: int
    last_message_preview: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class ConversationDetail:
    """Conversation with its document record and ordered messages."""

    conversation: ConversationRecord
    document: DocumentRecord
    messages: tuple[StoredMessage, ...] = ()


_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS documents (
    document_id        TEXT PRIMARY KEY,
    content_hash       TEXT NOT NULL,
    pipeline_signature TEXT NOT NULL,
    filename           TEXT NOT NULL,
    size_bytes         INTEGER NOT NULL CHECK (size_bytes > 0),
    page_count         INTEGER NOT NULL CHECK (page_count > 0),
    chunk_count        INTEGER NOT NULL DEFAULT 0 CHECK (chunk_count >= 0),
    embedding_model    TEXT NOT NULL,
    created_at         TEXT NOT NULL,
    last_seen_at       TEXT NOT NULL,
    UNIQUE (content_hash, pipeline_signature)
);

CREATE TABLE IF NOT EXISTS conversations (
    conversation_id TEXT PRIMARY KEY,
    document_id     TEXT NOT NULL
                    REFERENCES documents(document_id) ON DELETE RESTRICT,
    title           TEXT,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_conversations_updated
    ON conversations(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_conversations_document
    ON conversations(document_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS messages (
    message_id      TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL
                    REFERENCES conversations(conversation_id) ON DELETE CASCADE,
    turn_index      INTEGER NOT NULL CHECK (turn_index >= 0),
    role            TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content         TEXT NOT NULL DEFAULT '',
    status          TEXT,
    language        TEXT CHECK (language IS NULL OR language IN ('en', 'ar')),
    model           TEXT,
    error_code      TEXT,
    retrieval_json  TEXT,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    UNIQUE (conversation_id, turn_index, role),
    CHECK (
        (role = 'user' AND status IS NULL)
        OR (
            role = 'assistant'
            AND status IN ('pending', 'answered', 'insufficient_information', 'error')
        )
    )
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id, turn_index);

CREATE TABLE IF NOT EXISTS message_sources (
    message_id       TEXT NOT NULL
                     REFERENCES messages(message_id) ON DELETE CASCADE,
    source_index     INTEGER NOT NULL CHECK (source_index >= 0),
    document_id      TEXT NOT NULL,
    filename         TEXT NOT NULL,
    chunk_index      INTEGER NOT NULL CHECK (chunk_index >= 0),
    page_number      INTEGER NOT NULL CHECK (page_number >= 1),
    excerpt          TEXT NOT NULL,
    similarity_score REAL NOT NULL,
    section          TEXT,
    PRIMARY KEY (message_id, source_index)
);
"""


def _utc_now() -> str:
    """Return a lexicographically sortable ISO-8601 UTC timestamp."""
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _new_id() -> str:
    """Return a random identifier for conversations and messages."""
    return uuid.uuid4().hex


def _derive_title(question: str) -> str:
    """Build a short conversation title from the first user question."""
    collapsed = " ".join(question.split())
    return collapsed[:80]


def _preview(content: str | None) -> str | None:
    """Collapse and truncate a stored message for list previews."""
    if not content:
        return None
    collapsed = " ".join(content.split())
    return collapsed[:160]


def _require_text(value: str, name: str) -> str:
    """Validate that a required text field is non-empty."""
    cleaned = (value or "").strip()
    if not cleaned:
        raise ChatHistoryError(
            status_code=400,
            error_code="INVALID_ARGUMENT",
            message=f"{name} must not be empty.",
        )
    return cleaned


class ChatHistoryStore:
    """SQLite-backed document registry and chat history store."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        if db_path is None:
            # Imported lazily so the service does not import configuration at
            # module import time (keeps the module usable in isolated tests).
            from backend.app.core.config import get_settings

            db_path = get_settings().chat_db_path
        self._db_path = Path(db_path).expanduser().resolve()
        self._init_lock = Lock()
        self._initialized = False

    @property
    def db_path(self) -> Path:
        """Absolute path to the SQLite database file."""
        return self._db_path

    # ------------------------------------------------------------------
    # Connection & schema management
    # ------------------------------------------------------------------
    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a short-lived connection with consistent safety pragmas."""
        connection = sqlite3.connect(str(self._db_path), timeout=5.0)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA busy_timeout = 5000")
            connection.execute("PRAGMA synchronous = NORMAL")
            yield connection
        finally:
            connection.close()

    @contextmanager
    def _write_transaction(self) -> Iterator[sqlite3.Connection]:
        """Run a write transaction that never spans external HTTP calls."""
        with self._connect() as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")
                yield connection
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def initialize(self) -> None:
        """Create or migrate the schema. Safe to call repeatedly."""
        with self._init_lock:
            if self._initialized:
                return
            try:
                self._db_path.parent.mkdir(parents=True, exist_ok=True)
                with self._connect() as connection:
                    connection.execute("PRAGMA journal_mode = WAL")
                    version = int(
                        connection.execute("PRAGMA user_version").fetchone()[0]
                    )
                    if version > SCHEMA_VERSION:
                        raise ChatHistoryError(
                            status_code=500,
                            error_code="UNSUPPORTED_HISTORY_SCHEMA",
                            message=(
                                "The chat history database schema is newer than this "
                                "application version."
                            ),
                        )
                    connection.executescript(_SCHEMA_SQL)
                    if version < SCHEMA_VERSION:
                        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                    connection.commit()
            except ChatHistoryError:
                raise
            except (OSError, sqlite3.Error) as exc:
                raise ChatHistoryError(
                    status_code=500,
                    error_code="HISTORY_DATABASE_ERROR",
                    message="Unable to initialize the chat history database.",
                ) from exc
            self._initialized = True

    def _ensure_initialized(self) -> None:
        if not self._initialized:
            self.initialize()

    # ------------------------------------------------------------------
    # Row mapping
    # ------------------------------------------------------------------
    @staticmethod
    def _document_from_row(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            document_id=row["document_id"],
            content_hash=row["content_hash"],
            pipeline_signature=row["pipeline_signature"],
            filename=row["filename"],
            size_bytes=int(row["size_bytes"]),
            page_count=int(row["page_count"]),
            chunk_count=int(row["chunk_count"]),
            embedding_model=row["embedding_model"],
            created_at=row["created_at"],
            last_seen_at=row["last_seen_at"],
        )

    @staticmethod
    def _conversation_from_row(row: sqlite3.Row) -> ConversationRecord:
        return ConversationRecord(
            conversation_id=row["conversation_id"],
            document_id=row["document_id"],
            title=row["title"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _message_from_row(
        row: sqlite3.Row,
        sources: Sequence[StoredSource] = (),
    ) -> StoredMessage:
        retrieval: dict[str, Any] | None = None
        raw_retrieval = row["retrieval_json"]
        if raw_retrieval:
            try:
                parsed = json.loads(raw_retrieval)
            except (TypeError, ValueError):
                parsed = None
            if isinstance(parsed, dict):
                retrieval = parsed
        return StoredMessage(
            message_id=row["message_id"],
            conversation_id=row["conversation_id"],
            turn_index=int(row["turn_index"]),
            role=row["role"],
            content=row["content"],
            status=row["status"],
            language=row["language"],
            model=row["model"],
            error_code=row["error_code"],
            retrieval=retrieval,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            sources=tuple(sources),
        )

    @staticmethod
    def _source_from_row(row: sqlite3.Row) -> StoredSource:
        return StoredSource(
            source_index=int(row["source_index"]),
            document_id=row["document_id"],
            filename=row["filename"],
            chunk_index=int(row["chunk_index"]),
            page_number=int(row["page_number"]),
            excerpt=row["excerpt"],
            similarity_score=float(row["similarity_score"]),
            section=row["section"] or "",
        )

    # ------------------------------------------------------------------
    # Documents
    # ------------------------------------------------------------------
    def register_document(
        self,
        *,
        content_hash: str,
        pipeline_signature: str,
        filename: str,
        size_bytes: int,
        page_count: int,
        chunk_count: int,
        embedding_model: str,
        document_id: str | None = None,
    ) -> str:
        """Register a processed document version and return its canonical id.

        Documents are identified by ``(content_hash, pipeline_signature)`` so a
        re-upload of identical bytes processed with identical settings resumes
        the same document identity. Different processing settings create a new
        document version.
        """
        self._ensure_initialized()
        content_hash = _require_text(content_hash, "content_hash")
        pipeline_signature = _require_text(pipeline_signature, "pipeline_signature")
        filename = _require_text(filename, "filename")
        embedding_model = _require_text(embedding_model, "embedding_model")
        if int(size_bytes) <= 0:
            raise ChatHistoryError(
                status_code=400,
                error_code="INVALID_ARGUMENT",
                message="size_bytes must be greater than zero.",
            )
        if int(page_count) <= 0:
            raise ChatHistoryError(
                status_code=400,
                error_code="INVALID_ARGUMENT",
                message="page_count must be greater than zero.",
            )
        if int(chunk_count) < 0:
            raise ChatHistoryError(
                status_code=400,
                error_code="INVALID_ARGUMENT",
                message="chunk_count must not be negative.",
            )

        now = _utc_now()
        try:
            with self._write_transaction() as connection:
                existing = connection.execute(
                    "SELECT document_id FROM documents "
                    "WHERE content_hash = ? AND pipeline_signature = ?",
                    (content_hash, pipeline_signature),
                ).fetchone()
                if existing is not None:
                    connection.execute(
                        "UPDATE documents SET filename = ?, size_bytes = ?, "
                        "page_count = ?, chunk_count = ?, embedding_model = ?, "
                        "last_seen_at = ? WHERE document_id = ?",
                        (
                            filename,
                            int(size_bytes),
                            int(page_count),
                            int(chunk_count),
                            embedding_model,
                            now,
                            existing["document_id"],
                        ),
                    )
                    return str(existing["document_id"])

                new_id = document_id or uuid.uuid4().hex[:12]
                connection.execute(
                    "INSERT INTO documents (document_id, content_hash, "
                    "pipeline_signature, filename, size_bytes, page_count, "
                    "chunk_count, embedding_model, created_at, last_seen_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        new_id,
                        content_hash,
                        pipeline_signature,
                        filename,
                        int(size_bytes),
                        int(page_count),
                        int(chunk_count),
                        embedding_model,
                        now,
                        now,
                    ),
                )
                return new_id
        except sqlite3.IntegrityError as exc:
            # A concurrent insert may have won the unique constraint race.
            with self._connect() as connection:
                existing = connection.execute(
                    "SELECT document_id FROM documents "
                    "WHERE content_hash = ? AND pipeline_signature = ?",
                    (content_hash, pipeline_signature),
                ).fetchone()
            if existing is not None:
                return str(existing["document_id"])
            raise ChatHistoryError(
                status_code=409,
                error_code="DOCUMENT_ID_ALREADY_EXISTS",
                message="A different document already uses this document_id.",
            ) from exc
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to register the document in chat history storage.",
            ) from exc

    def get_document(self, document_id: str) -> DocumentRecord | None:
        """Return a persisted document record, or None when unknown."""
        self._ensure_initialized()
        document_id = _require_text(document_id, "document_id")
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT * FROM documents WHERE document_id = ?",
                    (document_id,),
                ).fetchone()
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to read the document registry.",
            ) from exc
        return self._document_from_row(row) if row is not None else None

    # ------------------------------------------------------------------
    # Conversations
    # ------------------------------------------------------------------
    def create_conversation(
        self,
        document_id: str,
        *,
        title: str | None = None,
    ) -> ConversationRecord:
        """Create a conversation for an existing document record."""
        self._ensure_initialized()
        document_id = _require_text(document_id, "document_id")
        cleaned_title = (title or "").strip() or None
        conversation_id = _new_id()
        now = _utc_now()
        try:
            with self._write_transaction() as connection:
                document = connection.execute(
                    "SELECT 1 FROM documents WHERE document_id = ?",
                    (document_id,),
                ).fetchone()
                if document is None:
                    raise ChatHistoryError(
                        status_code=404,
                        error_code="DOCUMENT_NOT_FOUND",
                        message=(
                            f"Document '{document_id}' is not registered in chat "
                            "history storage."
                        ),
                    )
                connection.execute(
                    "INSERT INTO conversations (conversation_id, document_id, "
                    "title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (conversation_id, document_id, cleaned_title, now, now),
                )
        except ChatHistoryError:
            raise
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to create the conversation.",
            ) from exc
        return ConversationRecord(
            conversation_id=conversation_id,
            document_id=document_id,
            title=cleaned_title,
            created_at=now,
            updated_at=now,
        )

    def get_conversation(
        self,
        conversation_id: str,
        *,
        with_messages: bool = True,
    ) -> ConversationDetail:
        """Return a conversation, its document record, and ordered messages."""
        self._ensure_initialized()
        conversation_id = _require_text(conversation_id, "conversation_id")
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT c.*, d.document_id AS doc_id, d.content_hash, "
                    "d.pipeline_signature, d.filename, d.size_bytes, d.page_count, "
                    "d.chunk_count, d.embedding_model, d.created_at AS doc_created_at, "
                    "d.last_seen_at "
                    "FROM conversations c JOIN documents d "
                    "ON d.document_id = c.document_id "
                    "WHERE c.conversation_id = ?",
                    (conversation_id,),
                ).fetchone()
                if row is None:
                    raise ChatHistoryError(
                        status_code=404,
                        error_code="CONVERSATION_NOT_FOUND",
                        message=f"Conversation '{conversation_id}' was not found.",
                    )

                document = DocumentRecord(
                    document_id=row["doc_id"],
                    content_hash=row["content_hash"],
                    pipeline_signature=row["pipeline_signature"],
                    filename=row["filename"],
                    size_bytes=int(row["size_bytes"]),
                    page_count=int(row["page_count"]),
                    chunk_count=int(row["chunk_count"]),
                    embedding_model=row["embedding_model"],
                    created_at=row["doc_created_at"],
                    last_seen_at=row["last_seen_at"],
                )
                conversation = ConversationRecord(
                    conversation_id=row["conversation_id"],
                    document_id=row["document_id"],
                    title=row["title"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                messages: list[StoredMessage] = []
                if with_messages:
                    message_rows = connection.execute(
                        "SELECT * FROM messages WHERE conversation_id = ? "
                        "ORDER BY turn_index ASC, "
                        "CASE role WHEN 'user' THEN 0 ELSE 1 END ASC",
                        (conversation_id,),
                    ).fetchall()
                    message_ids = [message_row["message_id"] for message_row in message_rows]
                    sources_by_message: dict[str, list[StoredSource]] = {
                        message_id: [] for message_id in message_ids
                    }
                    if message_ids:
                        placeholders = ", ".join("?" for _ in message_ids)
                        source_rows = connection.execute(
                            "SELECT * FROM message_sources "
                            f"WHERE message_id IN ({placeholders}) "
                            "ORDER BY message_id ASC, source_index ASC",
                            tuple(message_ids),
                        ).fetchall()
                        for source_row in source_rows:
                            sources_by_message[source_row["message_id"]].append(
                                self._source_from_row(source_row)
                            )
                    messages = [
                        self._message_from_row(
                            message_row,
                            sources_by_message[message_row["message_id"]],
                        )
                        for message_row in message_rows
                    ]
        except ChatHistoryError:
            raise
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to read the conversation.",
            ) from exc
        return ConversationDetail(
            conversation=conversation,
            document=document,
            messages=tuple(messages),
        )

    def _conversation_filters(
        self,
        *,
        document_id: str | None,
        include_empty: bool,
    ) -> tuple[list[str], list[Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if document_id is not None:
            clauses.append("c.document_id = ?")
            params.append(_require_text(document_id, "document_id"))
        if not include_empty:
            clauses.append(
                "EXISTS (SELECT 1 FROM messages m2 "
                "WHERE m2.conversation_id = c.conversation_id)"
            )
        return clauses, params

    def list_conversations(
        self,
        *,
        document_id: str | None = None,
        limit: int = DEFAULT_LIST_LIMIT,
        offset: int = 0,
        include_empty: bool = False,
    ) -> list[ConversationSummary]:
        """Return conversation summaries ordered by most recently updated."""
        self._ensure_initialized()
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_LIST_LIMIT:
            raise ChatHistoryError(
                status_code=400,
                error_code="INVALID_PAGINATION",
                message=f"limit must be an integer between 1 and {MAX_LIST_LIMIT}.",
            )
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ChatHistoryError(
                status_code=400,
                error_code="INVALID_PAGINATION",
                message="offset must be a non-negative integer.",
            )

        clauses, params = self._conversation_filters(
            document_id=document_id,
            include_empty=include_empty,
        )
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        try:
            with self._connect() as connection:
                rows = connection.execute(
                    "SELECT c.conversation_id, c.document_id, c.title, "
                    "c.created_at, c.updated_at, d.filename AS document_filename, "
                    "(SELECT COUNT(*) FROM messages m "
                    " WHERE m.conversation_id = c.conversation_id) AS message_count, "
                    "(SELECT m.content FROM messages m "
                    " WHERE m.conversation_id = c.conversation_id "
                    " AND m.content <> '' "
                    " ORDER BY m.turn_index DESC, "
                    " CASE m.role WHEN 'assistant' THEN 0 ELSE 1 END ASC "
                    " LIMIT 1) AS last_message "
                    "FROM conversations c JOIN documents d "
                    "ON d.document_id = c.document_id "
                    f"{where_sql} "
                    "ORDER BY c.updated_at DESC, c.conversation_id DESC "
                    "LIMIT ? OFFSET ?",
                    (*params, limit, offset),
                ).fetchall()
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to list conversations.",
            ) from exc

        return [
            ConversationSummary(
                conversation_id=row["conversation_id"],
                document_id=row["document_id"],
                document_filename=row["document_filename"],
                title=row["title"],
                message_count=int(row["message_count"]),
                last_message_preview=_preview(row["last_message"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def count_conversations(
        self,
        *,
        document_id: str | None = None,
        include_empty: bool = False,
    ) -> int:
        """Count conversations matching the same filters as the list method."""
        self._ensure_initialized()
        clauses, params = self._conversation_filters(
            document_id=document_id,
            include_empty=include_empty,
        )
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT COUNT(*) AS total FROM conversations c "
                    f"{where_sql}",
                    tuple(params),
                ).fetchone()
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to count conversations.",
            ) from exc
        return int(row["total"])

    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and cascade its messages and sources."""
        self._ensure_initialized()
        conversation_id = _require_text(conversation_id, "conversation_id")
        try:
            with self._write_transaction() as connection:
                cursor = connection.execute(
                    "DELETE FROM conversations WHERE conversation_id = ?",
                    (conversation_id,),
                )
                return cursor.rowcount > 0
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to delete the conversation.",
            ) from exc

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------
    def start_turn(
        self,
        conversation_id: str,
        question: str,
    ) -> tuple[StoredMessage, StoredMessage]:
        """Persist a user question and a pending assistant message atomically."""
        self._ensure_initialized()
        conversation_id = _require_text(conversation_id, "conversation_id")
        question = _require_text(question, "question")
        user_message_id = _new_id()
        assistant_message_id = _new_id()
        now = _utc_now()
        try:
            with self._write_transaction() as connection:
                conversation = connection.execute(
                    "SELECT conversation_id, title FROM conversations "
                    "WHERE conversation_id = ?",
                    (conversation_id,),
                ).fetchone()
                if conversation is None:
                    raise ChatHistoryError(
                        status_code=404,
                        error_code="CONVERSATION_NOT_FOUND",
                        message=f"Conversation '{conversation_id}' was not found.",
                    )
                next_turn = int(
                    connection.execute(
                        "SELECT COALESCE(MAX(turn_index), -1) + 1 AS next_turn "
                        "FROM messages WHERE conversation_id = ?",
                        (conversation_id,),
                    ).fetchone()["next_turn"]
                )
                connection.execute(
                    "INSERT INTO messages (message_id, conversation_id, "
                    "turn_index, role, content, status, created_at, updated_at) "
                    "VALUES (?, ?, ?, 'user', ?, NULL, ?, ?)",
                    (
                        user_message_id,
                        conversation_id,
                        next_turn,
                        question,
                        now,
                        now,
                    ),
                )
                connection.execute(
                    "INSERT INTO messages (message_id, conversation_id, "
                    "turn_index, role, content, status, created_at, updated_at) "
                    "VALUES (?, ?, ?, 'assistant', '', 'pending', ?, ?)",
                    (
                        assistant_message_id,
                        conversation_id,
                        next_turn,
                        now,
                        now,
                    ),
                )
                if not conversation["title"]:
                    connection.execute(
                        "UPDATE conversations SET title = ? WHERE conversation_id = ?",
                        (_derive_title(question), conversation_id),
                    )
                connection.execute(
                    "UPDATE conversations SET updated_at = ? WHERE conversation_id = ?",
                    (now, conversation_id),
                )
        except ChatHistoryError:
            raise
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to persist the conversation turn.",
            ) from exc

        common = {
            "conversation_id": conversation_id,
            "turn_index": next_turn,
            "language": None,
            "model": None,
            "error_code": None,
            "retrieval": None,
            "created_at": now,
            "updated_at": now,
        }
        return (
            StoredMessage(
                message_id=user_message_id,
                role="user",
                content=question,
                status=None,
                **common,
            ),
            StoredMessage(
                message_id=assistant_message_id,
                role="assistant",
                content="",
                status="pending",
                **common,
            ),
        )

    def get_message(self, message_id: str) -> StoredMessage:
        """Return one message with its sources, or raise ``NOT_FOUND``."""
        self._ensure_initialized()
        message_id = _require_text(message_id, "message_id")
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT * FROM messages WHERE message_id = ?",
                    (message_id,),
                ).fetchone()
                if row is None:
                    raise ChatHistoryError(
                        status_code=404,
                        error_code="MESSAGE_NOT_FOUND",
                        message=f"Message '{message_id}' was not found.",
                    )
                source_rows = connection.execute(
                    "SELECT * FROM message_sources WHERE message_id = ? "
                    "ORDER BY source_index ASC",
                    (message_id,),
                ).fetchall()
        except ChatHistoryError:
            raise
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to read the message.",
            ) from exc
        sources = tuple(self._source_from_row(source) for source in source_rows)
        return self._message_from_row(row, sources)

    def complete_message(
        self,
        message_id: str,
        *,
        content: str,
        status: str,
        language: str | None = None,
        model: str | None = None,
        retrieval_meta: Mapping[str, Any] | None = None,
        sources: Sequence[SourceSnapshot] = (),
    ) -> StoredMessage:
        """Store the grounded answer, retrieval metadata, and citation snapshots."""
        self._ensure_initialized()
        message_id = _require_text(message_id, "message_id")
        if status not in _COMPLETED_ASSISTANT_STATUSES:
            raise ChatHistoryError(
                status_code=400,
                error_code="INVALID_MESSAGE_STATUS",
                message=(
                    "status must be one of: "
                    + ", ".join(_COMPLETED_ASSISTANT_STATUSES)
                    + "."
                ),
            )
        if language is not None and language not in ("en", "ar"):
            raise ChatHistoryError(
                status_code=400,
                error_code="INVALID_LANGUAGE",
                message="language must be either 'en' or 'ar'.",
            )
        retrieval_json: str | None = None
        if retrieval_meta is not None:
            try:
                retrieval_json = json.dumps(
                    dict(retrieval_meta),
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
            except (TypeError, ValueError) as exc:
                raise ChatHistoryError(
                    status_code=400,
                    error_code="INVALID_RETRIEVAL_METADATA",
                    message="retrieval_meta must be JSON-serializable.",
                ) from exc

        now = _utc_now()
        try:
            with self._write_transaction() as connection:
                message = connection.execute(
                    "SELECT role FROM messages WHERE message_id = ?",
                    (message_id,),
                ).fetchone()
                if message is None:
                    raise ChatHistoryError(
                        status_code=404,
                        error_code="MESSAGE_NOT_FOUND",
                        message=f"Message '{message_id}' was not found.",
                    )
                if message["role"] != "assistant":
                    raise ChatHistoryError(
                        status_code=400,
                        error_code="INVALID_MESSAGE_ROLE",
                        message="Only assistant messages can be completed.",
                    )
                connection.execute(
                    "UPDATE messages SET content = ?, status = ?, language = ?, "
                    "model = ?, error_code = NULL, retrieval_json = ?, updated_at = ? "
                    "WHERE message_id = ?",
                    (
                        content,
                        status,
                        language,
                        model,
                        retrieval_json,
                        now,
                        message_id,
                    ),
                )
                connection.execute(
                    "DELETE FROM message_sources WHERE message_id = ?",
                    (message_id,),
                )
                for index, source in enumerate(sources):
                    connection.execute(
                        "INSERT INTO message_sources (message_id, source_index, "
                        "document_id, filename, chunk_index, page_number, excerpt, "
                        "similarity_score, section) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            message_id,
                            index,
                            source.document_id,
                            source.filename,
                            int(source.chunk_index),
                            int(source.page_number),
                            source.excerpt,
                            float(source.similarity_score),
                            source.section or "",
                        ),
                    )
                connection.execute(
                    "UPDATE conversations SET updated_at = ? "
                    "WHERE conversation_id = (SELECT conversation_id FROM messages "
                    "WHERE message_id = ?)",
                    (now, message_id),
                )
        except ChatHistoryError:
            raise
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to save the assistant response.",
            ) from exc
        return self.get_message(message_id)

    def fail_message(
        self,
        message_id: str,
        *,
        error_code: str,
        content: str = "",
    ) -> StoredMessage:
        """Mark an assistant message as failed while preserving the turn."""
        self._ensure_initialized()
        message_id = _require_text(message_id, "message_id")
        error_code = _require_text(error_code, "error_code")
        now = _utc_now()
        try:
            with self._write_transaction() as connection:
                message = connection.execute(
                    "SELECT role FROM messages WHERE message_id = ?",
                    (message_id,),
                ).fetchone()
                if message is None:
                    raise ChatHistoryError(
                        status_code=404,
                        error_code="MESSAGE_NOT_FOUND",
                        message=f"Message '{message_id}' was not found.",
                    )
                if message["role"] != "assistant":
                    raise ChatHistoryError(
                        status_code=400,
                        error_code="INVALID_MESSAGE_ROLE",
                        message="Only assistant messages can be failed.",
                    )
                connection.execute(
                    "UPDATE messages SET content = ?, status = 'error', "
                    "error_code = ?, retrieval_json = NULL, updated_at = ? "
                    "WHERE message_id = ?",
                    (content, error_code, now, message_id),
                )
                connection.execute(
                    "DELETE FROM message_sources WHERE message_id = ?",
                    (message_id,),
                )
                connection.execute(
                    "UPDATE conversations SET updated_at = ? "
                    "WHERE conversation_id = (SELECT conversation_id FROM messages "
                    "WHERE message_id = ?)",
                    (now, message_id),
                )
        except ChatHistoryError:
            raise
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to mark the assistant response as failed.",
            ) from exc
        return self.get_message(message_id)

    def mark_pending_interrupted(self) -> int:
        """Mark orphaned pending responses from a previous process as interrupted."""
        self._ensure_initialized()
        now = _utc_now()
        try:
            with self._write_transaction() as connection:
                cursor = connection.execute(
                    "UPDATE messages SET status = 'error', "
                    "error_code = 'GENERATION_INTERRUPTED', updated_at = ? "
                    "WHERE status = 'pending'",
                    (now,),
                )
                return cursor.rowcount
        except sqlite3.Error as exc:
            raise ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to recover interrupted responses.",
            ) from exc
