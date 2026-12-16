"""Tests for Phase 2 PDF upload, PyMuPDF extraction, deletion, and health metadata."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pymupdf
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app


def _make_text_pdf(page_texts: list[str | None]) -> bytes:
    """Generate an in-memory PDF with one page per entry (None creates a blank page)."""
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    try:
        return doc.tobytes()
    finally:
        doc.close()


def _make_image_only_pdf() -> bytes:
    """Generate an in-memory PDF containing vector shapes only (no extractable text)."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.draw_rect(pymupdf.Rect(50, 50, 200, 200), color=(0, 0, 0))
    try:
        return doc.tobytes()
    finally:
        doc.close()


def _make_encrypted_pdf() -> bytes:
    """Generate an in-memory password-protected PDF."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Confidential content")
    try:
        return doc.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw="secret123",
            owner_pw="owner123",
        )
    finally:
        doc.close()


class TestDocumentEndpoints(unittest.TestCase):
    """Integration tests for /api/documents/upload, /current, and /api/health."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.app = create_app(
            Settings(
                chat_db_path=str(Path(self._temp_dir.name) / "chat.sqlite3")
            )
        )
        self.client = TestClient(self.app)

    def test_valid_text_pdf_preserves_original_page_numbers(self) -> None:
        pdf_bytes = _make_text_pdf(["Page one alpha", None, "Page three gamma"])
        res = self.client.post(
            "/api/documents/upload",
            files={"file": ("../../nested/sample.pdf", pdf_bytes, "application/pdf")},
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()

        self.assertTrue(body["document_id"])
        self.assertEqual(body["filename"], "sample.pdf")
        self.assertEqual(body["size_bytes"], len(pdf_bytes))
        self.assertEqual(body["page_count"], 3)
        self.assertEqual(len(body["pages"]), 2)
        self.assertEqual(body["pages"][0]["page_number"], 1)
        self.assertIn("Page one alpha", body["pages"][0]["text"])
        self.assertEqual(body["pages"][1]["page_number"], 3)
        self.assertIn("Page three gamma", body["pages"][1]["text"])

    def test_invalid_file_extension_and_non_pdf_bytes(self) -> None:
        bad_ext = self.client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"hello world", "text/plain")},
        )
        self.assertEqual(bad_ext.status_code, 400)
        self.assertEqual(bad_ext.json()["detail"]["error_code"], "INVALID_FILE_TYPE")

        fake_pdf = self.client.post(
            "/api/documents/upload",
            files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
        )
        self.assertEqual(fake_pdf.status_code, 400)
        self.assertEqual(fake_pdf.json()["detail"]["error_code"], "INVALID_PDF_CONTENT")

        empty_pdf = self.client.post(
            "/api/documents/upload",
            files={"file": ("empty.pdf", b"", "application/pdf")},
        )
        self.assertEqual(empty_pdf.status_code, 400)
        self.assertEqual(empty_pdf.json()["detail"]["error_code"], "EMPTY_FILE")

    def test_corrupted_pdf(self) -> None:
        corrupt_bytes = b"%PDF-1.4\n1 0 obj\n<< /broken\n%%EOF"
        res = self.client.post(
            "/api/documents/upload",
            files={"file": ("corrupt.pdf", corrupt_bytes, "application/pdf")},
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["detail"]["error_code"], "CORRUPTED_PDF")

    def test_encrypted_pdf_rejected(self) -> None:
        enc_bytes = _make_encrypted_pdf()
        res = self.client.post(
            "/api/documents/upload",
            files={"file": ("locked.pdf", enc_bytes, "application/pdf")},
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["detail"]["error_code"], "ENCRYPTED_PDF")

    def test_pdf_without_extractable_text_rejected(self) -> None:
        img_pdf = _make_image_only_pdf()
        res = self.client.post(
            "/api/documents/upload",
            files={"file": ("scanned.pdf", img_pdf, "application/pdf")},
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["detail"]["error_code"], "NO_EXTRACTABLE_TEXT")

    def test_upload_size_and_page_limits(self) -> None:
        pdf_bytes = _make_text_pdf(["First page", "Second page", "Third page"])

        with patch.dict(os.environ, {"MAX_UPLOAD_BYTES": "100"}):
            too_big = self.client.post(
                "/api/documents/upload",
                files={"file": ("big.pdf", pdf_bytes, "application/pdf")},
            )
        self.assertEqual(too_big.status_code, 413)
        self.assertEqual(too_big.json()["detail"]["error_code"], "FILE_TOO_LARGE")

        with patch.dict(os.environ, {"MAX_PDF_PAGES": "2"}):
            too_many_pages = self.client.post(
                "/api/documents/upload",
                files={"file": ("long.pdf", pdf_bytes, "application/pdf")},
            )
        self.assertEqual(too_many_pages.status_code, 400)
        self.assertEqual(too_many_pages.json()["detail"]["error_code"], "PAGE_LIMIT_EXCEEDED")

    def test_replace_and_delete_active_document_and_health_metadata(self) -> None:
        async def fake_health(_settings, active_document=None):
            return {
                "status": "ok",
                "ollama_connected": True,
                "models": {
                    "llm": "granite3.3:2b",
                    "llm_available": True,
                    "embedding": "qwen3-embedding:0.6b",
                    "embedding_available": True,
                },
                "active_document": active_document,
                "detail": None,
            }

        with patch("backend.app.api.health.check_ollama_health", new=AsyncMock(side_effect=fake_health)):
            # 1. Initially empty
            health_empty = self.client.get("/api/health").json()
            self.assertIsNone(health_empty["active_document"])

            # 2. Upload first document
            doc1_bytes = _make_text_pdf(["Secret text doc one"])
            up1 = self.client.post(
                "/api/documents/upload",
                files={"file": ("first.pdf", doc1_bytes, "application/pdf")},
            ).json()

            # 3. Upload second document (replaces first)
            doc2_bytes = _make_text_pdf(["Confidential text doc two", "Second page"])
            up2 = self.client.post(
                "/api/documents/upload",
                files={"file": ("second.pdf", doc2_bytes, "application/pdf")},
            ).json()
            self.assertNotEqual(up1["document_id"], up2["document_id"])

            # 4. Health reports only second document metadata and NO extracted text
            health_loaded = self.client.get("/api/health").json()
            active = health_loaded["active_document"]
            self.assertIsNotNone(active)
            self.assertEqual(active["document_id"], up2["document_id"])
            self.assertEqual(active["filename"], "second.pdf")
            self.assertEqual(active["page_count"], 2)
            self.assertEqual(active["extracted_page_count"], 2)
            self.assertNotIn("pages", active)
            self.assertNotIn("Confidential text", str(health_loaded))

            # 5. Delete current document
            del_res = self.client.delete("/api/documents/current")
            self.assertEqual(del_res.status_code, 200)
            self.assertEqual(
                del_res.json(),
                {
                    "status": "cleared",
                    "removed_document_id": up2["document_id"],
                    "removed_filename": "second.pdf",
                },
            )

            # 6. Health reports null again
            health_after = self.client.get("/api/health").json()
            self.assertIsNone(health_after["active_document"])

            # 7. Idempotent delete when empty
            del_again = self.client.delete("/api/documents/current")
            self.assertEqual(del_again.status_code, 200)
            self.assertIsNone(del_again.json()["removed_document_id"])


if __name__ == "__main__":
    unittest.main()
