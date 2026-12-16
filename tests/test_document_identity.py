"""Tests for document identity: SHA-256 plus the processing pipeline signature."""

from dataclasses import replace
import hashlib
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import pymupdf
from fastapi.testclient import TestClient

from backend.app.core.config import Settings, get_settings
from backend.app.main import create_app
from backend.app.services import document_identity
from backend.app.services.document_identity import (
    build_pipeline_signature,
    compute_content_hash,
    compute_document_id,
    pipeline_components,
)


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


class TestPipelineSignature(unittest.TestCase):
    """The signature captures only pipeline-relevant settings and versions."""

    def setUp(self) -> None:
        self.settings = Settings()

    def test_content_hash_is_sha256_of_original_bytes(self) -> None:
        pdf_bytes = b"%PDF-1.4 fake bytes for hashing"
        self.assertEqual(
            compute_content_hash(pdf_bytes),
            hashlib.sha256(pdf_bytes).hexdigest(),
        )
        self.assertNotEqual(
            compute_content_hash(pdf_bytes),
            compute_content_hash(pdf_bytes + b"x"),
        )

    def test_signature_is_deterministic_and_well_formed(self) -> None:
        first = build_pipeline_signature(self.settings)
        second = build_pipeline_signature(self.settings)
        self.assertEqual(first, second)
        self.assertTrue(first.startswith("v1:"))
        digest = first.split(":", 1)[1]
        self.assertEqual(len(digest), 64)
        int(digest, 16)  # valid hex

    def test_influential_settings_and_pipeline_version_change_signature(self) -> None:
        baseline = build_pipeline_signature(self.settings)
        # Only settings that can change extracted pages, chunk boundaries, or
        # embedding vectors for an accepted PDF belong here.
        overrides = (
            {"chunk_target_tokens": self.settings.chunk_target_tokens + 1},
            {"chunk_overlap_tokens": self.settings.chunk_overlap_tokens + 1},
            {"embedding_model": "another-embedding-model"},
        )
        for override in overrides:
            with self.subTest(override=override):
                changed = build_pipeline_signature(
                    replace(self.settings, **override)
                )
                self.assertNotEqual(changed, baseline)

        with patch.object(document_identity, "PIPELINE_VERSION", 2):
            self.assertNotEqual(build_pipeline_signature(self.settings), baseline)

    def test_extraction_engine_version_changes_signature(self) -> None:
        baseline = build_pipeline_signature(
            self.settings,
            pymupdf_version="1.28.2",
        )
        changed = build_pipeline_signature(
            self.settings,
            pymupdf_version="1.29.0",
        )
        self.assertNotEqual(changed, baseline)

    def test_non_processing_settings_do_not_change_signature(self) -> None:
        baseline = build_pipeline_signature(self.settings)
        # These do not affect extracted pages/chunks/vectors for an accepted PDF:
        # - retrieval/LLM/UI/operational settings are unrelated to document content;
        # - MAX_UPLOAD_BYTES/MAX_PDF_PAGES are admission gates only;
        # - EMBED_BATCH_SIZE changes request batching, not text/model/order.
        unrelated = (
            {"llm_model": "another-llm:latest"},
            {"min_similarity_threshold": 0.9},
            {"summary_max_chunks": 99},
            {"summary_max_chars": 9999},
            {"default_retrieval_top_k": 9},
            {"max_retrieval_top_k": 19},
            {"llm_temperature": 0.9},
            {"llm_max_tokens": 999},
            {"arabic_query_instruction": "different instruction"},
            {"ollama_base_url": "http://example.test:11434"},
            {"ollama_chat_timeout_seconds": 1.0},
            {"ollama_embed_timeout_seconds": 1.0},
            {"chat_db_path": "/tmp/other.sqlite3"},
            {"cors_origins": ("http://example.test",)},
            {"max_upload_bytes": self.settings.max_upload_bytes + 1},
            {"max_pdf_pages": self.settings.max_pdf_pages + 1},
            {"embed_batch_size": self.settings.embed_batch_size + 1},
        )
        for override in unrelated:
            with self.subTest(override=override):
                self.assertEqual(
                    build_pipeline_signature(replace(self.settings, **override)),
                    baseline,
                )

    def test_components_are_canonical_and_document_id_is_stable(self) -> None:
        components = pipeline_components(self.settings)
        self.assertEqual(components["extraction"]["engine"], "pymupdf")
        self.assertEqual(
            components["chunking"]["target_tokens"],
            self.settings.chunk_target_tokens,
        )
        self.assertEqual(
            components["embeddings"]["model"],
            self.settings.embedding_model,
        )
        # Admission/batching controls must not leak into the signature.
        self.assertNotIn("max_upload_bytes", components["extraction"])
        self.assertNotIn("max_pdf_pages", components["extraction"])
        self.assertNotIn("batch_size", components["embeddings"])

        signature_a = build_pipeline_signature(self.settings)
        signature_b = build_pipeline_signature(
            replace(self.settings, chunk_target_tokens=123)
        )
        first = compute_document_id("hash-a", signature_a)
        self.assertEqual(first, compute_document_id("hash-a", signature_a))
        self.assertEqual(len(first), 64)
        int(first, 16)  # full SHA-256 hex digest
        self.assertNotEqual(first, compute_document_id("hash-b", signature_a))
        self.assertNotEqual(first, compute_document_id("hash-a", signature_b))

        # Distinct inputs must not collapse to the same id.
        ids = {
            compute_document_id("hash-a", signature_a),
            compute_document_id("hash-a", signature_b),
            compute_document_id("hash-b", signature_a),
            compute_document_id("hash-b", signature_b),
        }
        self.assertEqual(len(ids), 4)

        with self.assertRaises(ValueError):
            compute_document_id("", signature_a)


class TestUploadDocumentIdentity(unittest.TestCase):
    """Upload endpoint integration: stable ids, isolation, and consistency."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.db_path = Path(self._temp_dir.name) / "chat.sqlite3"
        self.app = create_app(Settings(chat_db_path=str(self.db_path)))
        self.client = TestClient(self.app)

    def _upload(self, pdf_bytes: bytes, filename: str = "document.pdf", env=None):
        with (
            patch(
                "backend.app.api.documents.generate_embeddings",
                new=AsyncMock(side_effect=_fake_embeddings),
            ),
            patch.dict(os.environ, env or {}, clear=False),
        ):
            return self.client.post(
                "/api/documents/upload",
                files={"file": (filename, pdf_bytes, "application/pdf")},
            )

    def _stored(self):
        stored = self.app.state.document_store.get_current()
        self.assertIsNotNone(stored)
        assert stored is not None
        return stored

    def _document_row_count(self) -> int:
        with sqlite3.connect(self.db_path) as connection:
            return int(
                connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            )

    def _last_seen_at(self, document_id: str) -> str:
        with sqlite3.connect(self.db_path) as connection:
            return str(
                connection.execute(
                    "SELECT last_seen_at FROM documents WHERE document_id = ?",
                    (document_id,),
                ).fetchone()[0]
            )

    def test_same_pdf_same_settings_reuses_document_id_and_updates_last_seen(self) -> None:
        pdf_bytes = _make_text_pdf(["Alpha identity page one", "Alpha identity page two"])

        first = self._upload(pdf_bytes)
        self.assertEqual(first.status_code, 200, first.text)
        first_body = first.json()
        first_stored = self._stored()
        first_chunks = first_stored.chunks
        first_id = first_body["document_id"]

        self.assertEqual(first_body["document_id"], first_stored.document_id)
        self.assertEqual(
            first_stored.content_hash,
            hashlib.sha256(pdf_bytes).hexdigest(),
        )
        self.assertEqual(
            first_stored.pipeline_signature,
            build_pipeline_signature(get_settings()),
        )
        self.assertEqual(
            first_id,
            compute_document_id(
                first_stored.content_hash,
                first_stored.pipeline_signature,
            ),
        )
        self.assertEqual(self._document_row_count(), 1)

        # Simulate an old registry timestamp, then prove re-upload refreshes it.
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                "UPDATE documents SET last_seen_at = ? WHERE document_id = ?",
                ("2000-01-01T00:00:00.000000Z", first_id),
            )
        stale = self._last_seen_at(first_id)

        second = self._upload(pdf_bytes)
        self.assertEqual(second.status_code, 200, second.text)
        second_body = second.json()
        second_stored = self._stored()

        self.assertEqual(second_body["document_id"], first_id)
        self.assertEqual(second_stored.document_id, first_id)
        self.assertEqual(self._document_row_count(), 1)
        self.assertGreater(self._last_seen_at(first_id), stale)

        # Canonicalization must not change extracted pages, chunks, or vectors.
        self.assertEqual(second_stored.filename, first_stored.filename)
        self.assertEqual(second_stored.size_bytes, first_stored.size_bytes)
        self.assertEqual(second_stored.page_count, first_stored.page_count)
        self.assertEqual(second_stored.pages, first_stored.pages)
        self.assertEqual(second_stored.chunks, first_chunks)
        self.assertEqual(second_stored.embedding_model, "qwen3-embedding:0.6b")

        # Retrieval still works against the canonical id and the same chunks.
        with patch(
            "backend.app.services.retrieval.generate_embeddings",
            new=AsyncMock(return_value=[(0.1, 0.2, 0.3)]),
        ):
            search = self.client.post(
                "/api/retrieval/search",
                json={
                    "question": "Alpha identity page one",
                    "document_id": first_id,
                },
            )
        self.assertEqual(search.status_code, 200, search.text)
        self.assertEqual(search.json()["document_id"], first_id)
        self.assertTrue(search.json()["results"])

    def test_different_pdf_produces_different_document_id(self) -> None:
        first = self._upload(_make_text_pdf(["First unique document"]))
        second = self._upload(_make_text_pdf(["Second unique document"]))
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        first_id = first.json()["document_id"]
        second_id = second.json()["document_id"]
        self.assertNotEqual(first_id, second_id)
        self.assertEqual(len(first_id), 64)
        self.assertEqual(len(second_id), 64)
        self.assertEqual(self._document_row_count(), 2)

    def test_admission_and_batch_settings_do_not_change_document_id(self) -> None:
        pdf_bytes = _make_text_pdf(["Admission limits should not affect accepted output"])
        baseline = self._upload(pdf_bytes)
        self.assertEqual(baseline.status_code, 200, baseline.text)
        baseline_id = baseline.json()["document_id"]
        baseline_sig = self._stored().pipeline_signature

        for env in (
            {"MAX_UPLOAD_BYTES": str(20 * 1024 * 1024)},
            {"MAX_PDF_PAGES": "200"},
            {"EMBED_BATCH_SIZE": "1"},
        ):
            with self.subTest(env=env):
                response = self._upload(pdf_bytes, env=env)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["document_id"], baseline_id)
                self.assertEqual(self._stored().pipeline_signature, baseline_sig)

        self.assertEqual(self._document_row_count(), 1)

    def test_changed_pipeline_setting_produces_new_document_id(self) -> None:
        pdf_bytes = _make_text_pdf(["Pipeline identity document"])

        first = self._upload(pdf_bytes)
        self.assertEqual(first.status_code, 200, first.text)
        second = self._upload(
            pdf_bytes,
            env={"EMBEDDING_MODEL": "alternate-embedding:test"},
        )
        self.assertEqual(second.status_code, 200, second.text)

        self.assertNotEqual(
            first.json()["document_id"],
            second.json()["document_id"],
        )
        self.assertEqual(
            self._stored().embedding_model,
            "alternate-embedding:test",
        )
        self.assertEqual(self._document_row_count(), 2)

    def test_restart_with_same_database_reuses_document_id(self) -> None:
        pdf_bytes = _make_text_pdf(["Restart identity document"])

        first = self._upload(pdf_bytes)
        self.assertEqual(first.status_code, 200, first.text)
        first_id = first.json()["document_id"]

        restarted_app = create_app(Settings(chat_db_path=str(self.db_path)))
        restarted_client = TestClient(restarted_app)
        with (
            patch(
                "backend.app.api.documents.generate_embeddings",
                new=AsyncMock(side_effect=_fake_embeddings),
            ),
        ):
            second = restarted_client.post(
                "/api/documents/upload",
                files={
                    "file": (
                        "document.pdf",
                        pdf_bytes,
                        "application/pdf",
                    )
                },
            )

        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second.json()["document_id"], first_id)
        self.assertEqual(
            restarted_app.state.document_store.get_current().document_id,
            first_id,
        )
        self.assertEqual(self._document_row_count(), 1)


if __name__ == "__main__":
    unittest.main()
