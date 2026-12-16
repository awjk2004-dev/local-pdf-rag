"""Tests for conversation history API endpoints (Phase 3)."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import pymupdf
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.services.chat_history import ChatHistoryStore, SourceSnapshot


def _make_text_pdf(page_texts: list[str]) -> bytes:
    """Create a small in-memory text PDF for upload tests."""
    document = pymupdf.open()
    try:
        for text in page_texts:
            page = document.new_page()
            page.insert_text((72, 72), text)
        return document.tobytes()
    finally:
        document.close()


async def _fake_embeddings(texts, _settings):
    return [(0.1 * (index + 1), 0.2, 0.3) for index, _ in enumerate(texts)]


class TestConversationsApi(unittest.TestCase):
    """Conversation CRUD/listing endpoints backed by SQLite."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.db_path = Path(self._temp_dir.name) / "chat.sqlite3"
        self.app = create_app(Settings(chat_db_path=str(self.db_path)))
        self.client = TestClient(self.app)
        self.store = self.app.state.chat_history

    def _upload(self, name: str = "manual.pdf", text: str = "Hello from PDF") -> dict:
        with patch(
            "backend.app.api.documents.generate_embeddings",
            new=AsyncMock(side_effect=_fake_embeddings),
        ):
            response = self.client.post(
                "/api/documents/upload",
                files={"file": (name, _make_text_pdf([text]), "application/pdf")},
            )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def _seed_turn(
        self,
        conversation_id: str,
        question: str,
        answer: str,
        *,
        status: str = "answered",
        sources: list[SourceSnapshot] | None = None,
    ) -> None:
        user_message, assistant_message = self.store.start_turn(conversation_id, question)
        self.assertEqual(user_message.role, "user")
        self.store.complete_message(
            assistant_message.message_id,
            content=answer,
            status=status,
            language="en",
            model="granite3.3:2b",
            retrieval_meta={
                "document_id": "doc",
                "filename": "manual.pdf",
                "top_k": 5,
                "total_chunks_searched": 1,
                "chunks_above_threshold": 1,
                "similarity_threshold": 0.35,
                "selection_mode": "threshold",
                "embedding_model": "qwen3-embedding:0.6b",
            },
            sources=sources or [],
        )

    def test_create_conversation_requires_registered_document(self) -> None:
        missing = self.client.post(
            "/api/conversations",
            json={"document_id": "missing-doc"},
        )
        self.assertEqual(missing.status_code, 404)
        detail = missing.json()["detail"]
        self.assertEqual(detail["error_code"], "DOCUMENT_NOT_FOUND")
        self.assertNotIn("traceback", str(detail).lower())

        uploaded = self._upload()
        created = self.client.post(
            "/api/conversations",
            json={"document_id": uploaded["document_id"], "title": "  First chat  "},
        )
        self.assertEqual(created.status_code, 200, created.text)
        body = created.json()["conversation"]
        self.assertEqual(body["document_id"], uploaded["document_id"])
        self.assertEqual(body["title"], "First chat")
        self.assertTrue(body["conversation_id"])
        self.assertTrue(body["created_at"].endswith("Z"))
        self.assertTrue(body["updated_at"].endswith("Z"))

    def test_list_conversations_filters_orders_and_paginates(self) -> None:
        doc_a = self._upload(name="a.pdf", text="Doc A")
        doc_b = self._upload(name="b.pdf", text="Doc B")

        conv_a_old = self.client.post(
            "/api/conversations", json={"document_id": doc_a["document_id"]}
        ).json()["conversation"]["conversation_id"]
        conv_a_new = self.client.post(
            "/api/conversations", json={"document_id": doc_a["document_id"]}
        ).json()["conversation"]["conversation_id"]
        conv_b = self.client.post(
            "/api/conversations", json={"document_id": doc_b["document_id"]}
        ).json()["conversation"]["conversation_id"]

        # Populate messages so previews exist and ordering is deterministic.
        self._seed_turn(conv_a_old, "A old question", "A old answer")
        self._seed_turn(conv_b, "B question", "B answer")
        self._seed_turn(conv_a_new, "A new question", "A new answer")

        all_list = self.client.get("/api/conversations")
        self.assertEqual(all_list.status_code, 200, all_list.text)
        payload = all_list.json()
        self.assertEqual(payload["total"], 3)
        self.assertEqual(payload["limit"], 50)
        self.assertEqual(payload["offset"], 0)
        self.assertEqual(
            [item["conversation_id"] for item in payload["items"]],
            [conv_a_new, conv_b, conv_a_old],
        )
        self.assertEqual(payload["items"][0]["document_filename"], "a.pdf")
        self.assertEqual(payload["items"][0]["message_count"], 2)
        self.assertEqual(payload["items"][0]["last_message_preview"], "A new answer")
        self.assertEqual(payload["items"][0]["title"], "A new question")

        filtered = self.client.get(
            f"/api/conversations?document_id={doc_a['document_id']}&limit=1&offset=1"
        )
        self.assertEqual(filtered.status_code, 200, filtered.text)
        filtered_payload = filtered.json()
        self.assertEqual(filtered_payload["total"], 2)
        self.assertEqual(filtered_payload["limit"], 1)
        self.assertEqual(filtered_payload["offset"], 1)
        self.assertEqual(
            [item["conversation_id"] for item in filtered_payload["items"]],
            [conv_a_old],
        )

        empty = self.client.get("/api/conversations?document_id=unknown-doc")
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["total"], 0)
        self.assertEqual(empty.json()["items"], [])

    def test_list_pagination_validation_errors(self) -> None:
        bad_limit = self.client.get("/api/conversations?limit=0")
        self.assertEqual(bad_limit.status_code, 400)
        self.assertEqual(bad_limit.json()["detail"]["error_code"], "INVALID_PAGINATION")

        bad_limit2 = self.client.get("/api/conversations?limit=201")
        self.assertEqual(bad_limit2.status_code, 400)
        self.assertEqual(bad_limit2.json()["detail"]["error_code"], "INVALID_PAGINATION")

        bad_offset = self.client.get("/api/conversations?offset=-1")
        self.assertEqual(bad_offset.status_code, 400)
        self.assertEqual(bad_offset.json()["detail"]["error_code"], "INVALID_PAGINATION")

        bad_types = self.client.get("/api/conversations?limit=abc&offset=1.2")
        self.assertEqual(bad_types.status_code, 422)

    def test_get_conversation_returns_ordered_messages_and_sources(self) -> None:
        uploaded = self._upload()
        conversation_id = self.client.post(
            "/api/conversations", json={"document_id": uploaded["document_id"]}
        ).json()["conversation"]["conversation_id"]

        _, assistant = self.store.start_turn(conversation_id, "What is covered?")
        self.store.complete_message(
            assistant.message_id,
            content="The document covers alpha and beta.",
            status="answered",
            language="en",
            model="granite3.3:2b",
            retrieval_meta={"top_k": 5, "chunks_above_threshold": 2},
            sources=[
                SourceSnapshot(
                    document_id=uploaded["document_id"],
                    filename="manual.pdf",
                    chunk_index=1,
                    page_number=2,
                    excerpt="Beta section excerpt",
                    similarity_score=0.91,
                    section="Beta",
                ),
                SourceSnapshot(
                    document_id=uploaded["document_id"],
                    filename="manual.pdf",
                    chunk_index=0,
                    page_number=1,
                    excerpt="Alpha section excerpt",
                    similarity_score=0.88,
                    section="Alpha",
                ),
            ],
        )
        self._seed_turn(
            conversation_id,
            "Anything else?",
            "The document does not contain this information.",
            status="insufficient_information",
            sources=[],
        )

        response = self.client.get(f"/api/conversations/{conversation_id}")
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["conversation"]["conversation_id"], conversation_id)
        self.assertEqual(body["document"]["document_id"], uploaded["document_id"])
        self.assertEqual(body["document"]["filename"], "manual.pdf")

        messages = body["messages"]
        self.assertEqual(
            [(m["role"], m["turn_index"]) for m in messages],
            [("user", 0), ("assistant", 0), ("user", 1), ("assistant", 1)],
        )
        self.assertEqual(messages[0]["status"], None)
        self.assertEqual(messages[1]["status"], "answered")
        self.assertEqual(messages[1]["language"], "en")
        self.assertEqual(messages[1]["model"], "granite3.3:2b")
        self.assertEqual(messages[1]["retrieval"]["chunks_above_threshold"], 2)
        self.assertEqual(
            [s["source_index"] for s in messages[1]["sources"]],
            [0, 1],
        )
        self.assertEqual(messages[1]["sources"][0]["excerpt"], "Beta section excerpt")
        self.assertEqual(messages[1]["sources"][0]["page_number"], 2)
        self.assertEqual(messages[1]["sources"][0]["section"], "Beta")
        self.assertEqual(messages[3]["status"], "insufficient_information")
        self.assertEqual(messages[3]["sources"], [])

        missing = self.client.get("/api/conversations/missing")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json()["detail"]["error_code"], "CONVERSATION_NOT_FOUND")

    def test_history_is_readable_after_app_restart_without_uploaded_pdf(self) -> None:
        uploaded = self._upload()
        conversation_id = self.client.post(
            "/api/conversations", json={"document_id": uploaded["document_id"]}
        ).json()["conversation"]["conversation_id"]
        _, assistant = self.store.start_turn(conversation_id, "Persisted question")
        self.store.complete_message(
            assistant.message_id,
            content="Persisted answer",
            status="answered",
            language="en",
            model="granite3.3:2b",
            retrieval_meta={"top_k": 3},
            sources=[
                SourceSnapshot(
                    document_id=uploaded["document_id"],
                    filename="manual.pdf",
                    chunk_index=0,
                    page_number=1,
                    excerpt="Persisted excerpt",
                    similarity_score=0.77,
                    section="Intro",
                )
            ],
        )

        restarted_app = create_app(Settings(chat_db_path=str(self.db_path)))
        restarted_client = TestClient(restarted_app)

        listed = restarted_client.get("/api/conversations")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["total"], 1)
        self.assertEqual(listed.json()["items"][0]["conversation_id"], conversation_id)

        detail = restarted_client.get(f"/api/conversations/{conversation_id}")
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        self.assertEqual(body["conversation"]["conversation_id"], conversation_id)
        self.assertEqual(body["messages"][1]["content"], "Persisted answer")
        self.assertEqual(body["messages"][1]["sources"][0]["excerpt"], "Persisted excerpt")
        # No active uploaded document is required for reading history.
        self.assertIsNone(restarted_app.state.document_store.get_current())

    def test_delete_conversation_cascades_messages_but_keeps_document(self) -> None:
        uploaded = self._upload()
        conversation_id = self.client.post(
            "/api/conversations", json={"document_id": uploaded["document_id"]}
        ).json()["conversation"]["conversation_id"]
        _, assistant = self.store.start_turn(conversation_id, "To be deleted")
        self.store.complete_message(
            assistant.message_id,
            content="Answer",
            status="answered",
            language="en",
            model="granite3.3:2b",
            sources=[
                SourceSnapshot(
                    document_id=uploaded["document_id"],
                    filename="manual.pdf",
                    chunk_index=0,
                    page_number=1,
                    excerpt="Excerpt",
                    similarity_score=0.5,
                    section="",
                )
            ],
        )

        deleted = self.client.delete(f"/api/conversations/{conversation_id}")
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(deleted.json()["status"], "deleted")
        self.assertEqual(deleted.json()["conversation_id"], conversation_id)

        missing = self.client.get(f"/api/conversations/{conversation_id}")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json()["detail"]["error_code"], "CONVERSATION_NOT_FOUND")

        missing_delete = self.client.delete(f"/api/conversations/{conversation_id}")
        self.assertEqual(missing_delete.status_code, 404)
        self.assertEqual(missing_delete.json()["detail"]["error_code"], "CONVERSATION_NOT_FOUND")

        # Document registry remains (history identity), and active upload is untouched.
        self.assertIsNotNone(self.store.get_document(uploaded["document_id"]))
        self.assertIsNotNone(self.app.state.document_store.get_current())

    def test_sqlite_errors_are_not_leaked(self) -> None:
        uploaded = self._upload()
        broken_app = create_app(Settings(chat_db_path=str(self.db_path / "missing" / "chat.sqlite3")))
        # Point to a path whose parent will be removed after init behavior is bypassed by direct failure.
        broken_app.state.chat_history = ChatHistoryStore(self.db_path)
        broken_client = TestClient(broken_app)

        # Force the store to raise a ChatHistoryError that simulates DB failure.
        with patch.object(
            broken_app.state.chat_history,
            "list_conversations",
            side_effect=__import__("backend.app.services.chat_history", fromlist=["ChatHistoryError"]).ChatHistoryError(
                status_code=500,
                error_code="HISTORY_DATABASE_ERROR",
                message="Unable to list conversations.",
            ),
        ):
            response = broken_client.get("/api/conversations")

        self.assertEqual(response.status_code, 500)
        detail = response.json()["detail"]
        self.assertEqual(detail["error_code"], "HISTORY_DATABASE_ERROR")
        self.assertEqual(detail["message"], "Unable to list conversations.")
        self.assertNotIn("sqlite", str(detail).lower())
        self.assertNotIn("traceback", str(detail).lower())

        # Sanity: normal app still works (no global state corruption).
        ok = self.client.post("/api/conversations", json={"document_id": uploaded["document_id"]})
        self.assertEqual(ok.status_code, 200, ok.text)


if __name__ == "__main__":
    unittest.main()
