"""Tests for Stage 3: bilingual page-aware chunking, Ollama embeddings, and store lifecycle."""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pymupdf
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.services.chunker import (
    chunk_document_pages,
    chunk_page_text,
    estimate_tokens,
)
from backend.app.services.document_store import ExtractedPage
from backend.app.services.embeddings import EmbeddingServiceError, generate_embeddings


def _make_pdf_bytes(page_texts: list[str]) -> bytes:
    """Create a small in-memory text PDF for upload tests."""
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    try:
        return doc.tobytes()
    finally:
        doc.close()


class TestChunking(unittest.TestCase):
    """Tests for token approximation, boundaries, overlap, and page isolation."""

    def test_empty_and_whitespace_text(self) -> None:
        self.assertEqual(estimate_tokens(""), 0)
        self.assertEqual(estimate_tokens("   \n\t  "), 0)
        self.assertEqual(chunk_page_text("", 1), [])
        self.assertEqual(chunk_page_text("   \n\n ", 2), [])
        self.assertEqual(chunk_document_pages([]), [])

    def test_arabic_and_english_token_approximation_and_chunking(self) -> None:
        english_sample = "Local PDF retrieval keeps sensitive documents private."
        arabic_sample = "يعتمد المساعد المحلي على استرجاع المقاطع من ملفات PDF بخصوصية تامة."

        self.assertGreater(estimate_tokens(english_sample), 0)
        self.assertGreater(estimate_tokens(arabic_sample), 0)

        # Equal character lengths in Arabic should estimate more tokens than English ASCII
        same_len_en = "word " * 40
        same_len_ar = "كلمة " * 40
        self.assertGreater(estimate_tokens(same_len_ar), estimate_tokens(same_len_en))

        long_ar = " ".join(
            [f"الجملة رقم {i}: يعالج النظام النصوص العربية محلياً بدقة ووضوح." for i in range(1, 70)]
        )
        chunks = chunk_page_text(long_ar, page_number=4, target_tokens=500, overlap_tokens=80)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertEqual(chunk.page_number, 4)
            self.assertLessEqual(chunk.estimated_tokens, 500)

    def test_paragraph_sentence_boundaries_and_overlap(self) -> None:
        sentences = [
            f"Sentence {i}: Local indexing processes each PDF page carefully for retrieval."
            for i in range(1, 65)
        ]
        page_text = "\n\n".join(
            [" ".join(sentences[i : i + 5]) for i in range(0, len(sentences), 5)]
        )

        chunks = chunk_page_text(page_text, page_number=2, target_tokens=500, overlap_tokens=80)
        self.assertGreaterEqual(len(chunks), 2)

        for i in range(len(chunks) - 1):
            curr_text = chunks[i].text
            next_text = chunks[i + 1].text
            self.assertLessEqual(chunks[i].estimated_tokens, 500)
            # Verify overlap: the trailing words of chunk i appear at the start of chunk i+1
            tail_words = " ".join(curr_text.split()[-6:])
            self.assertIn(tail_words, next_text)

    def test_pages_never_combine_and_preserve_original_page_numbers(self) -> None:
        pages = [
            ExtractedPage(page_number=1, text="First page unique marker ALPHA."),
            ExtractedPage(page_number=3, text="Third page unique marker GAMMA."),
        ]
        chunks = chunk_document_pages(pages, target_tokens=500, overlap_tokens=80)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0].page_number, 1)
        self.assertIn("ALPHA", chunks[0].text)
        self.assertNotIn("GAMMA", chunks[0].text)
        self.assertEqual(chunks[1].page_number, 3)
        self.assertIn("GAMMA", chunks[1].text)
        self.assertNotIn("ALPHA", chunks[1].text)
        self.assertEqual([c.chunk_index for c in chunks], [0, 1])


class TestEmbeddingsAndStorage(unittest.TestCase):
    """Tests for Ollama /api/embed client, failures, and store lifecycle."""

    def test_generate_embeddings_batches_and_parses_vectors(self) -> None:
        seen_batches: list[list[str]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/api/embed")
            payload = json.loads(request.content.decode("utf-8"))
            self.assertEqual(payload["model"], "qwen3-embedding:0.6b")
            batch = payload["input"]
            seen_batches.append(batch)
            vectors = [[float(i + 1), 0.5, -0.25] for i in range(len(batch))]
            return httpx.Response(200, json={"embeddings": vectors})

        settings = Settings(embed_batch_size=2)
        texts = ["chunk zero", "chunk one", "chunk two"]

        async def run() -> list[tuple[float, ...]]:
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                return await generate_embeddings(texts, settings, client=client)

        vectors = asyncio.run(run())
        self.assertEqual(len(seen_batches), 2)
        self.assertEqual(seen_batches[0], ["chunk zero", "chunk one"])
        self.assertEqual(seen_batches[1], ["chunk two"])
        self.assertEqual(len(vectors), 3)
        self.assertEqual(vectors[0], (1.0, 0.5, -0.25))

    def test_generate_embeddings_handles_ollama_errors_gracefully(self) -> None:
        settings = Settings()

        def unreachable_handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("Connection refused", request=request)

        async def run_unreachable() -> None:
            async with httpx.AsyncClient(transport=httpx.MockTransport(unreachable_handler)) as c:
                await generate_embeddings(["hello"], settings, client=c)

        with self.assertRaises(EmbeddingServiceError) as ctx1:
            asyncio.run(run_unreachable())
        self.assertEqual(ctx1.exception.status_code, 503)
        self.assertEqual(ctx1.exception.error_code, "OLLAMA_UNREACHABLE")

        def bad_count_handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"embeddings": []})

        async def run_bad_count() -> None:
            async with httpx.AsyncClient(transport=httpx.MockTransport(bad_count_handler)) as c:
                await generate_embeddings(["hello"], settings, client=c)

        with self.assertRaises(EmbeddingServiceError) as ctx2:
            asyncio.run(run_bad_count())
        self.assertEqual(ctx2.exception.status_code, 502)
        self.assertEqual(ctx2.exception.error_code, "INVALID_EMBEDDING_RESPONSE")

    def test_upload_stores_chunks_and_vectors_and_replacement_clears_previous(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        app = create_app(
            Settings(chat_db_path=str(Path(temp_dir.name) / "chat.sqlite3"))
        )
        client = TestClient(app)

        async def fake_embed(texts, _settings):
            return [(0.1 * (i + 1), 0.2, 0.3) for i in range(len(texts))]

        with patch("backend.app.api.documents.generate_embeddings", new=AsyncMock(side_effect=fake_embed)):
            pdf1 = _make_pdf_bytes(["Doc one page one", "Doc one page two"])
            res1 = client.post(
                "/api/documents/upload",
                files={"file": ("doc1.pdf", pdf1, "application/pdf")},
            )
            self.assertEqual(res1.status_code, 200)
            body1 = res1.json()
            self.assertEqual(body1["chunk_count"], 2)
            self.assertEqual(body1["embedding_model"], "qwen3-embedding:0.6b")

            stored1 = app.state.document_store.get_current()
            self.assertIsNotNone(stored1)
            self.assertEqual(len(stored1.chunks), 2)
            self.assertEqual(stored1.chunks[0].page_number, 1)
            self.assertEqual(stored1.chunks[1].page_number, 2)
            self.assertEqual(stored1.chunks[0].embedding, (0.1, 0.2, 0.3))

            # Replacing with doc2 replaces chunks and vectors in memory
            pdf2 = _make_pdf_bytes(["Doc two single page"])
            res2 = client.post(
                "/api/documents/upload",
                files={"file": ("doc2.pdf", pdf2, "application/pdf")},
            )
            self.assertEqual(res2.status_code, 200)
            stored2 = app.state.document_store.get_current()
            self.assertIsNotNone(stored2)
            self.assertNotEqual(stored1.document_id, stored2.document_id)
            self.assertEqual(len(stored2.chunks), 1)
            self.assertIn("Doc two", stored2.chunks[0].text)

        # Failed replacement must preserve existing active document
        failing_embed = AsyncMock(
            side_effect=EmbeddingServiceError(
                status_code=503,
                error_code="OLLAMA_UNREACHABLE",
                message="Ollama down",
            )
        )
        with patch("backend.app.api.documents.generate_embeddings", new=failing_embed):
            pdf3 = _make_pdf_bytes(["Doc three should fail"])
            res3 = client.post(
                "/api/documents/upload",
                files={"file": ("doc3.pdf", pdf3, "application/pdf")},
            )
            self.assertEqual(res3.status_code, 503)
            self.assertEqual(res3.json()["detail"]["error_code"], "OLLAMA_UNREACHABLE")
            still_stored = app.state.document_store.get_current()
            self.assertIsNotNone(still_stored)
            self.assertEqual(still_stored.document_id, stored2.document_id)

        # Deleting current document clears chunks and vectors too
        del_res = client.delete("/api/documents/current")
        self.assertEqual(del_res.status_code, 200)
        self.assertIsNone(app.state.document_store.get_current())


if __name__ == "__main__":
    unittest.main()
