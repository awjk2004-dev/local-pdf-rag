"""Live end-to-end flow against a real local Ollama (opt-in).

Skipped by default so the regular suite stays hermetic and fast. Enable with:

    LOCAL_PDF_RAG_LIVE_E2E=1 .venv/bin/python -m unittest tests.test_live_e2e -v

The test uploads a generated PDF through the real API, asks grounded
English and Arabic questions, checks citations and the
insufficient-information path, then deletes the document. It needs Ollama
running locally with both configured models pulled; when Ollama is not
reachable the test skips itself instead of failing.
"""

import os
import tempfile
import unittest
from pathlib import Path

import httpx
import pymupdf
from fastapi.testclient import TestClient

from backend.app.core.config import Settings, get_settings
from backend.app.main import create_app


def _ollama_models_available() -> bool:
    settings = get_settings()
    try:
        response = httpx.get(
            f"{settings.ollama_base_url}/api/tags",
            timeout=5,
        )
        if response.status_code != 200:
            return False
        names = {
            model.get("name")
            for model in response.json().get("models", [])
            if isinstance(model, dict)
        }
        return settings.llm_model in names and settings.embedding_model in names
    except Exception:
        return False


def _make_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page1 = doc.new_page()
    page1.insert_textbox(
        pymupdf.Rect(72, 72, 520, 400),
        "The local PDF assistant runs entirely on this computer. "
        "It uses granite3.3:2b via Ollama for grounded answers and "
        "qwen3-embedding:0.6b for retrieval. Support for this system expires in 2027.",
        fontsize=11,
    )
    page2 = doc.new_page()
    page2.insert_textbox(
        pymupdf.Rect(72, 72, 520, 400),
        "The backup procedure runs every day at 03:00 AM. "
        "Backups are stored locally on the same disk.",
        fontsize=11,
    )
    try:
        return doc.tobytes()
    finally:
        doc.close()


@unittest.skipUnless(
    os.getenv("LOCAL_PDF_RAG_LIVE_E2E") == "1",
    "live E2E disabled; set LOCAL_PDF_RAG_LIVE_E2E=1 (requires local Ollama)",
)
class TestLiveEndToEnd(unittest.TestCase):
    """Real upload -> grounded EN/AR answers -> insufficient -> delete flow."""

    def test_upload_ask_sources_insufficient_and_delete(self) -> None:
        if not _ollama_models_available():
            self.skipTest("Ollama unreachable or required models not pulled")

        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        client = TestClient(
            create_app(
                Settings(chat_db_path=str(Path(temp_dir.name) / "chat.sqlite3"))
            )
        )
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("live_e2e.pdf", _make_pdf_bytes(), "application/pdf")},
        )
        self.assertEqual(upload.status_code, 200, upload.text)
        uploaded = upload.json()
        doc_id = uploaded["document_id"]
        self.assertGreaterEqual(uploaded["chunk_count"], 2)
        self.assertEqual(uploaded["page_count"], 2)

        # Grounded English question with page citations.
        en = client.post(
            "/api/chat/ask",
            json={
                "question": (
                    "Which model does the local runtime use for grounded "
                    "answers, and when does support expire?"
                ),
                "document_id": doc_id,
            },
        )
        self.assertEqual(en.status_code, 200, en.text)
        en_body = en.json()
        self.assertEqual(en_body["status"], "answered")
        self.assertIn("granite3.3:2b", en_body["answer"])
        self.assertIn("2027", en_body["answer"])
        self.assertTrue(en_body["sources"])
        self.assertTrue(
            any(source["page_number"] == 1 for source in en_body["sources"])
        )
        self.assertTrue(
            any("granite3.3:2b" in source["excerpt"] for source in en_body["sources"])
        )

        # Arabic question gets an Arabic answer.
        ar = client.post(
            "/api/chat/ask",
            json={
                "question": "ما النموذج المستخدم لتوليد الإجابات؟",
                "document_id": doc_id,
            },
        )
        self.assertEqual(ar.status_code, 200, ar.text)
        ar_body = ar.json()
        self.assertEqual(ar_body["status"], "answered")
        self.assertEqual(ar_body["language"], "ar")
        self.assertIn("granite3.3:2b", ar_body["answer"])

        # Question the document cannot answer -> insufficient information.
        irrelevant = client.post(
            "/api/chat/ask",
            json={
                "question": "What is the capital of France and its population in 2024?",
                "document_id": doc_id,
            },
        )
        self.assertEqual(irrelevant.status_code, 200, irrelevant.text)
        irrelevant_body = irrelevant.json()
        self.assertEqual(irrelevant_body["status"], "insufficient_information")
        self.assertEqual(irrelevant_body["sources"], [])

        # Deleting clears the backend document; further asks then 404.
        deleted = client.delete("/api/documents/current")
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(deleted.json()["removed_document_id"], doc_id)

        after_delete = client.post(
            "/api/chat/ask",
            json={"question": "Anything?", "document_id": doc_id},
        )
        self.assertEqual(after_delete.status_code, 404)
        self.assertEqual(
            after_delete.json()["detail"]["error_code"],
            "NO_ACTIVE_DOCUMENT",
        )


if __name__ == "__main__":
    unittest.main()
