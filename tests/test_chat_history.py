"""Tests for the SQLite-backed chat history store (Phase 1)."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import os

from backend.app.core.config import DEFAULT_CHAT_DB_PATH, get_settings
from backend.app.services.chat_history import (
    ChatHistoryError,
    ChatHistoryStore,
    SourceSnapshot,
)


class TestChatHistoryStore(unittest.TestCase):
    """Schema, document registry, conversation, message, and citation storage."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._temp_dir.name) / "history" / "chat.sqlite3"
        self.store = ChatHistoryStore(self.db_path)
        self.store.initialize()

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _register_document(
        self,
        *,
        document_id: str = "doc-1",
        content_hash: str = "hash-1",
        pipeline_signature: str = "pipeline-1",
        filename: str = "manual.pdf",
        chunk_count: int = 4,
    ) -> str:
        return self.store.register_document(
            content_hash=content_hash,
            pipeline_signature=pipeline_signature,
            filename=filename,
            size_bytes=2048,
            page_count=3,
            chunk_count=chunk_count,
            embedding_model="qwen3-embedding:0.6b",
            document_id=document_id,
        )

    def _create_turn(
        self,
        conversation_id: str,
        question: str = "What are the listed skills?",
    ):
        return self.store.start_turn(conversation_id, question)

    def _source(self, index: int = 0, **overrides) -> SourceSnapshot:
        defaults = {
            "document_id": "doc-1",
            "filename": "manual.pdf",
            "chunk_index": index,
            "page_number": index + 1,
            "excerpt": f"Excerpt number {index}",
            "similarity_score": 0.75 + (index / 100),
            "section": "Skills",
        }
        defaults.update(overrides)
        return SourceSnapshot(**defaults)

    def _query_scalar(self, sql: str, params: tuple = ()):
        with sqlite3.connect(self.db_path) as connection:
            return connection.execute(sql, params).fetchone()[0]

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    def test_initialize_creates_schema_and_is_idempotent(self) -> None:
        self.assertTrue(self.db_path.is_file())
        with sqlite3.connect(self.db_path) as connection:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]

        self.assertTrue(
            {"documents", "conversations", "messages", "message_sources"}.issubset(
                tables
            )
        )
        self.assertEqual(version, 1)
        self.assertEqual(journal_mode.lower(), "wal")

        # Re-initialization must not fail or reset data.
        self.store.initialize()
        self.assertEqual(self._query_scalar("SELECT COUNT(*) FROM documents"), 0)

    # ------------------------------------------------------------------
    # Documents
    # ------------------------------------------------------------------
    def test_register_document_deduplicates_content_and_pipeline(self) -> None:
        first_id = self._register_document(document_id="doc-1")
        self.assertEqual(first_id, "doc-1")

        second_id = self._register_document(
            document_id="ignored-id",
            filename="renamed.pdf",
            chunk_count=9,
        )
        self.assertEqual(second_id, "doc-1")

        document = self.store.get_document("doc-1")
        self.assertIsNotNone(document)
        assert document is not None
        self.assertEqual(document.filename, "renamed.pdf")
        self.assertEqual(document.chunk_count, 9)

        # Same bytes processed with different processing settings is a new
        # document version, not the same conversation target.
        other_id = self._register_document(
            document_id="doc-pipeline-2",
            pipeline_signature="pipeline-2",
        )
        self.assertNotEqual(other_id, "doc-1")
        self.assertIsNotNone(self.store.get_document("doc-pipeline-2"))

        # Same content/pipeline with a conflicting explicit id resolves to the
        # canonical existing document.
        self.assertEqual(
            self._register_document(document_id="doc-conflict"),
            "doc-1",
        )

    def test_register_document_validates_required_fields(self) -> None:
        for kwargs in (
            {"content_hash": "  "},
            {"pipeline_signature": ""},
            {"filename": ""},
            {"embedding_model": " "},
        ):
            base = {
                "content_hash": "hash-x",
                "pipeline_signature": "pipeline-x",
                "filename": "x.pdf",
                "size_bytes": 10,
                "page_count": 1,
                "chunk_count": 1,
                "embedding_model": "model",
                "document_id": "doc-x",
            }
            base.update(kwargs)
            with self.assertRaises(ChatHistoryError) as ctx:
                self.store.register_document(**base)
            self.assertEqual(ctx.exception.error_code, "INVALID_ARGUMENT")

    # ------------------------------------------------------------------
    # Conversations
    # ------------------------------------------------------------------
    def test_create_and_get_conversation_requires_registered_document(self) -> None:
        with self.assertRaises(ChatHistoryError) as ctx:
            self.store.create_conversation("missing-doc")
        self.assertEqual(ctx.exception.status_code, 404)
        self.assertEqual(ctx.exception.error_code, "DOCUMENT_NOT_FOUND")

        self._register_document()
        conversation = self.store.create_conversation("doc-1")
        self.assertEqual(conversation.document_id, "doc-1")
        self.assertIsNone(conversation.title)
        self.assertTrue(conversation.created_at.endswith("Z"))

        detail = self.store.get_conversation(conversation.conversation_id)
        self.assertEqual(detail.conversation, conversation)
        self.assertEqual(detail.document.document_id, "doc-1")
        self.assertEqual(detail.messages, ())

        # Reading metadata only avoids loading the message graph.
        without_messages = self.store.get_conversation(
            conversation.conversation_id,
            with_messages=False,
        )
        self.assertEqual(without_messages.messages, ())

        with self.assertRaises(ChatHistoryError) as missing:
            self.store.get_conversation("missing-conversation")
        self.assertEqual(missing.exception.status_code, 404)
        self.assertEqual(missing.exception.error_code, "CONVERSATION_NOT_FOUND")

    def test_explicit_conversation_title_is_kept(self) -> None:
        self._register_document()
        conversation = self.store.create_conversation("doc-1", title="  My chat  ")
        self.assertEqual(conversation.title, "My chat")

    # ------------------------------------------------------------------
    # Messages & citations
    # ------------------------------------------------------------------
    def test_turn_persistence_round_trips_messages_and_sources(self) -> None:
        self._register_document()
        conversation = self.store.create_conversation("doc-1")

        user_message, assistant_message = self._create_turn(
            conversation.conversation_id,
            "  What   are the listed skills?  ",
        )
        self.assertEqual(user_message.role, "user")
        self.assertEqual(user_message.content, "What   are the listed skills?")
        self.assertIsNone(user_message.status)
        self.assertEqual(assistant_message.role, "assistant")
        self.assertEqual(assistant_message.status, "pending")
        self.assertEqual(user_message.turn_index, 0)
        self.assertEqual(assistant_message.turn_index, 0)

        # First turn derives the conversation title.
        self.assertEqual(
            self.store.get_conversation(conversation.conversation_id).conversation.title,
            "What are the listed skills?",
        )

        retrieval = {
            "document_id": "doc-1",
            "filename": "manual.pdf",
            "top_k": 5,
            "total_chunks_searched": 12,
            "chunks_above_threshold": 2,
            "similarity_threshold": 0.35,
            "selection_mode": "threshold",
            "embedding_model": "qwen3-embedding:0.6b",
        }
        sources = [self._source(1), self._source(0)]
        completed = self.store.complete_message(
            assistant_message.message_id,
            content="The second skill is SQL.",
            status="answered",
            language="en",
            model="granite3.3:2b",
            retrieval_meta=retrieval,
            sources=sources,
        )
        self.assertEqual(completed.status, "answered")
        self.assertEqual(completed.language, "en")
        self.assertEqual(completed.model, "granite3.3:2b")
        self.assertEqual(completed.retrieval, retrieval)
        self.assertEqual([src.source_index for src in completed.sources], [0, 1])
        self.assertEqual(
            [src.chunk_index for src in completed.sources],
            [1, 0],
        )
        self.assertEqual(completed.sources[0].excerpt, "Excerpt number 1")
        self.assertAlmostEqual(completed.sources[0].similarity_score, 0.76)
        self.assertEqual(completed.sources[0].section, "Skills")

        # Second turn: independent question, no sources (insufficient path).
        second_user, second_assistant = self._create_turn(
            conversation.conversation_id,
            "What is the notice period?",
        )
        self.assertEqual(second_user.turn_index, 1)
        self.assertEqual(second_assistant.turn_index, 1)
        self.store.complete_message(
            second_assistant.message_id,
            content="The document does not contain this information.",
            status="insufficient_information",
            language="en",
            model="granite3.3:2b",
            retrieval_meta=retrieval,
        )

        detail = self.store.get_conversation(conversation.conversation_id)
        self.assertEqual(
            [message.role for message in detail.messages],
            ["user", "assistant", "user", "assistant"],
        )
        self.assertEqual(
            [message.turn_index for message in detail.messages],
            [0, 0, 1, 1],
        )
        self.assertEqual(detail.messages[1].sources, completed.sources)
        self.assertEqual(detail.messages[3].status, "insufficient_information")
        self.assertEqual(detail.messages[3].sources, ())

        # A new store instance on the same file restores everything.
        reopened = ChatHistoryStore(self.db_path)
        reopened.initialize()
        restored = reopened.get_conversation(conversation.conversation_id)
        self.assertEqual(restored.document.filename, "manual.pdf")
        self.assertEqual(len(restored.messages), 4)
        self.assertEqual(restored.messages[1].sources[0].excerpt, "Excerpt number 1")
        self.assertEqual(restored.messages[1].retrieval, retrieval)

    def test_complete_message_validates_role_status_and_language(self) -> None:
        self._register_document()
        conversation = self.store.create_conversation("doc-1")
        user_message, assistant_message = self._create_turn(
            conversation.conversation_id
        )

        with self.assertRaises(ChatHistoryError) as role_error:
            self.store.complete_message(
                user_message.message_id,
                content="not allowed",
                status="answered",
            )
        self.assertEqual(role_error.exception.error_code, "INVALID_MESSAGE_ROLE")

        with self.assertRaises(ChatHistoryError) as status_error:
            self.store.complete_message(
                assistant_message.message_id,
                content="not allowed",
                status="pending",
            )
        self.assertEqual(status_error.exception.error_code, "INVALID_MESSAGE_STATUS")

        with self.assertRaises(ChatHistoryError) as language_error:
            self.store.complete_message(
                assistant_message.message_id,
                content="not allowed",
                status="answered",
                language="fr",
            )
        self.assertEqual(language_error.exception.error_code, "INVALID_LANGUAGE")

        with self.assertRaises(ChatHistoryError) as missing:
            self.store.complete_message(
                "missing-message",
                content="not allowed",
                status="answered",
            )
        self.assertEqual(missing.exception.status_code, 404)
        self.assertEqual(missing.exception.error_code, "MESSAGE_NOT_FOUND")

    def test_complete_message_replaces_previous_sources(self) -> None:
        self._register_document()
        conversation = self.store.create_conversation("doc-1")
        _, assistant = self._create_turn(conversation.conversation_id)

        self.store.complete_message(
            assistant.message_id,
            content="first",
            status="answered",
            sources=[self._source(0), self._source(1)],
        )
        updated = self.store.complete_message(
            assistant.message_id,
            content="second",
            status="answered",
            sources=[self._source(4)],
        )
        self.assertEqual(updated.content, "second")
        self.assertEqual(len(updated.sources), 1)
        self.assertEqual(updated.sources[0].chunk_index, 4)
        self.assertEqual(
            self._query_scalar(
                "SELECT COUNT(*) FROM message_sources WHERE message_id = ?",
                (assistant.message_id,),
            ),
            1,
        )

    def test_fail_message_persists_error_details(self) -> None:
        self._register_document()
        conversation = self.store.create_conversation("doc-1")
        _, assistant = self._create_turn(conversation.conversation_id)

        failed = self.store.fail_message(
            assistant.message_id,
            error_code="GENERATION_TIMEOUT",
            content="Timed out waiting for Ollama.",
        )
        self.assertEqual(failed.status, "error")
        self.assertEqual(failed.error_code, "GENERATION_TIMEOUT")
        self.assertEqual(failed.content, "Timed out waiting for Ollama.")
        self.assertIsNone(failed.retrieval)

    def test_mark_pending_interrupted_only_touches_pending_rows(self) -> None:
        self._register_document()

        pending_conversation = self.store.create_conversation("doc-1")
        _, pending_message = self._create_turn(pending_conversation.conversation_id)

        done_conversation = self.store.create_conversation("doc-1")
        _, done_message = self._create_turn(
            done_conversation.conversation_id,
            "Completed question?",
        )
        self.store.complete_message(
            done_message.message_id,
            content="Completed answer.",
            status="answered",
        )

        self.assertEqual(self.store.mark_pending_interrupted(), 1)
        interrupted = self.store.get_message(pending_message.message_id)
        self.assertEqual(interrupted.status, "error")
        self.assertEqual(interrupted.error_code, "GENERATION_INTERRUPTED")
        self.assertEqual(
            self.store.get_message(done_message.message_id).status,
            "answered",
        )
        self.assertEqual(self.store.mark_pending_interrupted(), 0)

    # ------------------------------------------------------------------
    # Listing
    # ------------------------------------------------------------------
    def test_list_conversations_filters_orders_and_paginates(self) -> None:
        self._register_document(document_id="doc-1", content_hash="hash-1")
        self._register_document(
            document_id="doc-2",
            content_hash="hash-2",
            filename="second.pdf",
        )

        empty = self.store.create_conversation("doc-1")
        first = self.store.create_conversation("doc-1")
        _, first_assistant = self._create_turn(
            first.conversation_id,
            "First question?",
        )
        second = self.store.create_conversation("doc-2")
        _, second_assistant = self._create_turn(
            second.conversation_id,
            "Second document question?",
        )

        # Complete the first conversation last so it is the most recent.
        self.store.complete_message(
            second_assistant.message_id,
            content="Second answer.",
            status="answered",
        )
        self.store.complete_message(
            first_assistant.message_id,
            content="First answer.",
            status="answered",
        )

        listed = self.store.list_conversations()
        self.assertEqual(
            [item.conversation_id for item in listed],
            [first.conversation_id, second.conversation_id],
        )
        self.assertNotIn(empty.conversation_id, [item.conversation_id for item in listed])
        self.assertEqual(listed[0].message_count, 2)
        self.assertEqual(listed[0].last_message_preview, "First answer.")
        self.assertEqual(listed[0].document_filename, "manual.pdf")
        self.assertEqual(listed[0].title, "First question?")
        self.assertEqual(
            self.store.count_conversations(),
            2,
        )

        with_empty = self.store.list_conversations(include_empty=True)
        self.assertEqual(len(with_empty), 3)
        self.assertEqual(self.store.count_conversations(include_empty=True), 3)

        only_second_document = self.store.list_conversations(document_id="doc-2")
        self.assertEqual(
            [item.conversation_id for item in only_second_document],
            [second.conversation_id],
        )
        self.assertEqual(
            self.store.count_conversations(document_id="doc-2"),
            1,
        )

        page = self.store.list_conversations(limit=1, offset=1)
        self.assertEqual([item.conversation_id for item in page], [second.conversation_id])

        with self.assertRaises(ChatHistoryError) as bad_limit:
            self.store.list_conversations(limit=0)
        self.assertEqual(bad_limit.exception.error_code, "INVALID_PAGINATION")
        with self.assertRaises(ChatHistoryError) as bad_offset:
            self.store.list_conversations(offset=-1)
        self.assertEqual(bad_offset.exception.error_code, "INVALID_PAGINATION")

    def test_pending_preview_falls_back_to_question(self) -> None:
        self._register_document()
        conversation = self.store.create_conversation("doc-1")
        self._create_turn(conversation.conversation_id, "Pending question?")

        listed = self.store.list_conversations()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0].last_message_preview, "Pending question?")

    # ------------------------------------------------------------------
    # Deletion
    # ------------------------------------------------------------------
    def test_delete_conversation_cascades_and_keeps_document(self) -> None:
        self._register_document()
        conversation = self.store.create_conversation("doc-1")
        _, assistant = self._create_turn(conversation.conversation_id)
        self.store.complete_message(
            assistant.message_id,
            content="Grounded answer.",
            status="answered",
            sources=[self._source(0), self._source(1)],
        )

        self.assertTrue(self.store.delete_conversation(conversation.conversation_id))
        self.assertEqual(
            self._query_scalar("SELECT COUNT(*) FROM messages"),
            0,
        )
        self.assertEqual(
            self._query_scalar("SELECT COUNT(*) FROM message_sources"),
            0,
        )
        self.assertIsNotNone(self.store.get_document("doc-1"))
        with self.assertRaises(ChatHistoryError):
            self.store.get_conversation(conversation.conversation_id)
        self.assertFalse(self.store.delete_conversation(conversation.conversation_id))


class TestChatHistoryConfiguration(unittest.TestCase):
    """The database path is configurable and has a safe project-local default."""

    def test_chat_db_path_env_override_and_default(self) -> None:
        with patch.dict(os.environ, {"CHAT_DB_PATH": "/tmp/custom-history.sqlite3"}):
            self.assertEqual(
                get_settings().chat_db_path,
                "/tmp/custom-history.sqlite3",
            )

        with patch.dict(os.environ, {"CHAT_DB_PATH": "   "}):
            self.assertEqual(get_settings().chat_db_path, DEFAULT_CHAT_DB_PATH)

        self.assertTrue(DEFAULT_CHAT_DB_PATH.endswith("data/chat_history.sqlite3"))


if __name__ == "__main__":
    unittest.main()
