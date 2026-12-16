"""Phase 4: /api/chat/ask integration with persisted chat history."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.services.document_store import (
    DocumentChunk,
    ExtractedPage,
    StoredDocument,
)


def _seed_document(
    app,
    *,
    doc_id: str = "doc-1",
    filename: str = "manual.pdf",
    chunks: tuple[DocumentChunk, ...] | None = None,
) -> StoredDocument:
    chunks = chunks or (
        DocumentChunk(0, 1, "Alpha skill is Python.", 6, (1.0, 0.0, 0.0), section="Skills"),
        DocumentChunk(1, 2, "Beta skill is SQL.", 6, (0.9, 0.1, 0.0), section="Skills"),
    )
    doc = StoredDocument(
        document_id=doc_id,
        filename=filename,
        size_bytes=2048,
        page_count=2,
        pages=(ExtractedPage(page_number=1, text="placeholder"),),
        chunks=chunks,
        embedding_model="qwen3-embedding:0.6b",
        content_hash="hash-" + doc_id,
        pipeline_signature="pipeline-test",
    )
    app.state.document_store.set_current(doc)
    return doc


class TestChatHistoryIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.db_path = Path(self._temp_dir.name) / "chat.sqlite3"
        self.app = create_app(Settings(chat_db_path=str(self.db_path)))
        self.client = TestClient(self.app)
        self.store = self.app.state.chat_history

    def _register_and_create_conversation(self, doc: StoredDocument) -> str:
        self.store.register_document(
            content_hash=doc.content_hash or "hash-" + doc.document_id,
            pipeline_signature=doc.pipeline_signature or "pipeline-test",
            filename=doc.filename,
            size_bytes=doc.size_bytes,
            page_count=doc.page_count,
            chunk_count=len(doc.chunks),
            embedding_model=doc.embedding_model,
            document_id=doc.document_id,
        )
        response = self.client.post(
            "/api/conversations",
            json={"document_id": doc.document_id},
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["conversation"]["conversation_id"]

    def test_stateless_question_without_conversation_id_still_works(self) -> None:
        _seed_document(self.app, doc_id="doc-stateless")
        with (
            patch(
                "backend.app.services.retrieval.generate_embeddings",
                new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
            ),
            patch(
                "backend.app.services.answer_generator.request_ollama_chat",
                new=AsyncMock(return_value="Alpha skill is Python."),
            ),
        ):
            res = self.client.post(
                "/api/chat/ask",
                json={"question": "What is the alpha skill?", "document_id": "doc-stateless"},
            )

        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["status"], "answered")
        self.assertNotIn("conversation_id", body)
        # No conversation rows created by stateless ask.
        self.assertEqual(self.store.count_conversations(include_empty=True), 0)

    def test_successful_answer_is_persisted_with_sources(self) -> None:
        doc = _seed_document(self.app, doc_id="doc-ok")
        conversation_id = self._register_and_create_conversation(doc)

        with (
            patch(
                "backend.app.services.retrieval.generate_embeddings",
                new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
            ),
            patch(
                "backend.app.services.answer_generator.request_ollama_chat",
                new=AsyncMock(return_value="Alpha skill is Python."),
            ),
        ):
            res = self.client.post(
                "/api/chat/ask",
                json={
                    "question": "What is the alpha skill?",
                    "document_id": doc.document_id,
                    "conversation_id": conversation_id,
                },
            )

        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["conversation_id"], conversation_id)
        self.assertEqual(body["status"], "answered")
        self.assertTrue(body["sources"])

        detail = self.store.get_conversation(conversation_id)
        self.assertEqual([m.role for m in detail.messages], ["user", "assistant"])
        self.assertEqual(detail.messages[0].content, "What is the alpha skill?")
        self.assertEqual(detail.messages[1].status, "answered")
        self.assertEqual(detail.messages[1].content, "Alpha skill is Python.")
        self.assertEqual(detail.messages[1].language, "en")
        self.assertEqual(detail.messages[1].model, "granite3.3:2b")
        self.assertIsNotNone(detail.messages[1].retrieval)
        self.assertGreaterEqual(len(detail.messages[1].sources), 1)
        self.assertEqual(detail.messages[1].sources[0].page_number, body["sources"][0]["page_number"])
        self.assertEqual(detail.messages[1].sources[0].excerpt, body["sources"][0]["excerpt"])

    def test_insufficient_information_is_persisted(self) -> None:
        doc = _seed_document(
            self.app,
            doc_id="doc-insufficient",
            chunks=(DocumentChunk(0, 1, "Completely unrelated.", 3, (0.0, 1.0, 0.0)),),
        )
        conversation_id = self._register_and_create_conversation(doc)

        with (
            patch(
                "backend.app.services.retrieval.generate_embeddings",
                new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
            ),
            patch(
                "backend.app.services.answer_generator.request_ollama_chat",
                new=AsyncMock(return_value="Should not be called"),
            ) as mock_chat,
            patch.dict("os.environ", {"MIN_SIMILARITY_THRESHOLD": "0.9"}),
        ):
            res = self.client.post(
                "/api/chat/ask",
                json={
                    "question": "What is the warranty?",
                    "document_id": doc.document_id,
                    "conversation_id": conversation_id,
                },
            )

        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["status"], "insufficient_information")
        self.assertEqual(body["sources"], [])
        mock_chat.assert_not_awaited()

        detail = self.store.get_conversation(conversation_id)
        self.assertEqual(detail.messages[1].status, "insufficient_information")
        self.assertEqual(detail.messages[1].sources, ())

    def test_generation_error_is_saved_and_no_pending_left(self) -> None:
        doc = _seed_document(self.app, doc_id="doc-err")
        conversation_id = self._register_and_create_conversation(doc)

        with (
            patch(
                "backend.app.services.retrieval.generate_embeddings",
                new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
            ),
            patch(
                "backend.app.services.answer_generator.request_ollama_chat",
                new=AsyncMock(side_effect=RuntimeError("boom")),
            ),
        ):
            res = self.client.post(
                "/api/chat/ask",
                json={
                    "question": "What is alpha?",
                    "document_id": doc.document_id,
                    "conversation_id": conversation_id,
                },
            )

        self.assertEqual(res.status_code, 500, res.text)
        self.assertEqual(res.json()["detail"]["error_code"], "INTERNAL_ERROR")

        detail = self.store.get_conversation(conversation_id)
        self.assertEqual([m.role for m in detail.messages], ["user", "assistant"])
        self.assertEqual(detail.messages[1].status, "error")
        self.assertEqual(detail.messages[1].error_code, "GENERATION_FAILED")
        self.assertEqual(self.store.mark_pending_interrupted(), 0)

    def test_unknown_conversation_and_document_mismatch_are_rejected(self) -> None:
        doc = _seed_document(self.app, doc_id="doc-a")
        self._register_and_create_conversation(doc)
        other = _seed_document(self.app, doc_id="doc-b", filename="other.pdf")
        self.store.register_document(
            content_hash="hash-doc-b",
            pipeline_signature="pipeline-test",
            filename=other.filename,
            size_bytes=other.size_bytes,
            page_count=other.page_count,
            chunk_count=len(other.chunks),
            embedding_model=other.embedding_model,
            document_id=other.document_id,
        )
        other_conversation = self.client.post(
            "/api/conversations", json={"document_id": "doc-b"}
        ).json()["conversation"]["conversation_id"]

        missing = self.client.post(
            "/api/chat/ask",
            json={
                "question": "Hi",
                "document_id": "doc-a",
                "conversation_id": "missing-conv",
            },
        )
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json()["detail"]["error_code"], "CONVERSATION_NOT_FOUND")

        mismatch = self.client.post(
            "/api/chat/ask",
            json={
                "question": "Hi",
                "document_id": "doc-a",
                "conversation_id": other_conversation,
            },
        )
        self.assertEqual(mismatch.status_code, 409)
        self.assertEqual(
            mismatch.json()["detail"]["error_code"], "CONVERSATION_DOCUMENT_MISMATCH"
        )

        # No turns should be created by rejected requests.
        detail = self.store.get_conversation(other_conversation)
        self.assertEqual(detail.messages, ())

    def test_follow_up_context_is_passed_and_scoped_to_conversation(self) -> None:
        doc = _seed_document(self.app, doc_id="doc-followup")
        conv_a = self._register_and_create_conversation(doc)
        conv_b = self._register_and_create_conversation(doc)

        captured = []

        async def fake_chat(messages, _settings, client=None):
            captured.append(messages)
            user = messages[-1]["content"]
            if "second skill" in user.lower():
                return "The second skill is SQL."
            return "Alpha skill is Python."

        with (
            patch(
                "backend.app.services.retrieval.generate_embeddings",
                new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
            ),
            patch(
                "backend.app.services.answer_generator.request_ollama_chat",
                new=AsyncMock(side_effect=fake_chat),
            ),
        ):
            first = self.client.post(
                "/api/chat/ask",
                json={
                    "question": "What skills are listed?",
                    "document_id": doc.document_id,
                    "conversation_id": conv_a,
                },
            )
            second = self.client.post(
                "/api/chat/ask",
                json={
                    "question": "Explain the second skill",
                    "document_id": doc.document_id,
                    "conversation_id": conv_a,
                },
            )
            third = self.client.post(
                "/api/chat/ask",
                json={
                    "question": "What skills are listed?",
                    "document_id": doc.document_id,
                    "conversation_id": conv_b,
                },
            )

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(third.status_code, 200, third.text)

        # First call in conv A has no prior turns.
        self.assertNotIn("<conversation_history>", captured[0][1]["content"])
        # Second call sees prior turn from conv A.
        second_prompt = captured[1][1]["content"]
        self.assertIn("<conversation_history>", second_prompt)
        self.assertIn("What skills are listed?", second_prompt)
        self.assertIn("Alpha skill is Python.", second_prompt)
        self.assertIn("Explain the second skill", second_prompt)
        # Third call is a different conversation: must not see conv A history.
        third_prompt = captured[2][1]["content"]
        self.assertNotIn("<conversation_history>", third_prompt)
        self.assertNotIn("Explain the second skill", third_prompt)

    def test_pending_turns_are_marked_interrupted_on_startup(self) -> None:
        doc = _seed_document(self.app, doc_id="doc-pending")
        conversation_id = self._register_and_create_conversation(doc)
        # Simulate a crash mid-generation: turn exists but assistant still pending.
        self.store.start_turn(conversation_id, "Interrupted question")

        restarted = create_app(Settings(chat_db_path=str(self.db_path)))
        with TestClient(restarted):
            pass

        detail = self.store.get_conversation(conversation_id)
        assistant = [m for m in detail.messages if m.role == "assistant"][0]
        self.assertEqual(assistant.status, "error")
        self.assertEqual(assistant.error_code, "GENERATION_INTERRUPTED")

    def test_invalid_language_does_not_create_turn(self) -> None:
        doc = _seed_document(self.app, doc_id="doc-lang")
        conversation_id = self._register_and_create_conversation(doc)

        res = self.client.post(
            "/api/chat/ask",
            json={
                "question": "Hello",
                "document_id": doc.document_id,
                "conversation_id": conversation_id,
                "language": "fr",
            },
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["detail"]["error_code"], "INVALID_LANGUAGE")
        detail = self.store.get_conversation(conversation_id)
        self.assertEqual(detail.messages, ())


if __name__ == "__main__":
    unittest.main()
