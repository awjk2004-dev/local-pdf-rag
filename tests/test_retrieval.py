"""Tests for Stage 4: cosine-similarity retrieval and POST /api/retrieval/search."""

import math
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services.document_store import (
    DocumentChunk,
    ExtractedPage,
    StoredDocument,
)
from backend.app.services.embeddings import EmbeddingServiceError
from backend.app.services.retrieval import cosine_similarity, normalize_vector


def _seed_document(
    app,
    *,
    doc_id: str = "doc123",
    filename: str = "sample.pdf",
    chunks: tuple[DocumentChunk, ...],
) -> None:
    """Populate app.state.document_store directly for isolated unit tests."""
    doc = StoredDocument(
        document_id=doc_id,
        filename=filename,
        size_bytes=1024,
        page_count=max((c.page_number for c in chunks), default=1),
        pages=(ExtractedPage(page_number=1, text="placeholder"),),
        chunks=chunks,
        embedding_model="qwen3-embedding:0.6b",
    )
    app.state.document_store.set_current(doc)


class TestRetrievalMath(unittest.TestCase):
    """Tests for vector normalization and cosine similarity safety."""

    def test_zero_norm_vectors_do_not_divide_by_zero(self) -> None:
        self.assertEqual(normalize_vector([0.0, 0.0, 0.0]), (0.0, 0.0, 0.0))
        self.assertEqual(cosine_similarity([0.0, 0.0, 0.0], [1.0, 2.0, 3.0]), 0.0)
        self.assertEqual(cosine_similarity([1.0, 2.0, 3.0], [0.0, 0.0, 0.0]), 0.0)

    def test_mismatched_and_non_finite_vectors_raise(self) -> None:
        with self.assertRaises(ValueError):
            cosine_similarity([1.0, 0.0], [1.0, 0.0, 0.0])
        with self.assertRaises(ValueError):
            cosine_similarity([math.nan, 1.0], [1.0, 0.0])
        with self.assertRaises(ValueError):
            cosine_similarity([], [])


class TestRetrievalEndpoint(unittest.TestCase):
    """Tests for POST /api/retrieval/search using mocked Ollama embeddings."""

    def setUp(self) -> None:
        self.app = create_app()
        self.client = TestClient(self.app)

    def test_english_match_ranking_page_numbers_and_no_vector_leak(self) -> None:
        chunks = (
            DocumentChunk(0, 1, "General introduction without models.", 8, (0.1, 0.9, 0.0)),
            DocumentChunk(1, 3, "Ollama uses granite3.3:2b and qwen3-embedding:0.6b.", 10, (0.98, 0.1, 0.0)),
            DocumentChunk(2, 6, "Deployment notes on local CPU usage.", 8, (0.6, 0.6, 0.0)),
        )
        _seed_document(self.app, doc_id="eng-doc", filename="architecture.pdf", chunks=chunks)

        mock_embed = AsyncMock(return_value=[(1.0, 0.0, 0.0)])
        with patch("backend.app.services.retrieval.generate_embeddings", new=mock_embed):
            res = self.client.post(
                "/api/retrieval/search",
                json={"question": "Which Ollama models are used?", "document_id": "eng-doc"},
            )

        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["question"], "Which Ollama models are used?")
        self.assertEqual(body["document_id"], "eng-doc")
        self.assertEqual(body["filename"], "architecture.pdf")
        self.assertEqual(body["top_k"], 5)
        self.assertEqual(body["total_chunks_searched"], 3)

        results = body["results"]
        self.assertEqual(len(results), 3)
        # Ranked descending by similarity
        self.assertEqual([r["chunk_index"] for r in results], [1, 2, 0])
        self.assertEqual([r["page_number"] for r in results], [3, 6, 1])
        self.assertGreater(results[0]["similarity_score"], results[1]["similarity_score"])
        self.assertGreater(results[1]["similarity_score"], results[2]["similarity_score"])
        self.assertIn("granite3.3:2b", results[0]["text"])
        for item in results:
            self.assertNotIn("embedding", item)

    def test_arabic_question_and_arabic_document_chunks(self) -> None:
        chunks = (
            DocumentChunk(0, 2, "مقدمة عامة حول النظام.", 8, (0.0, 1.0, 0.0)),
            DocumentChunk(1, 5, "يعتمد النظام على البحث المحلي باستخدام التشابه الجيبي.", 12, (0.95, 0.2, 0.0)),
        )
        _seed_document(self.app, doc_id="ar-doc", filename="arabic_guide.pdf", chunks=chunks)

        mock_embed = AsyncMock(return_value=[(1.0, 0.0, 0.0)])
        with patch("backend.app.services.retrieval.generate_embeddings", new=mock_embed):
            res = self.client.post(
                "/api/retrieval/search",
                json={
                    "question": "كيف يعمل البحث المحلي؟",
                    "document_id": "ar-doc",
                    "top_k": 1,
                },
            )

        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["question"], "كيف يعمل البحث المحلي؟")
        self.assertEqual(len(body["results"]), 1)
        self.assertEqual(body["results"][0]["chunk_index"], 1)
        self.assertEqual(body["results"][0]["page_number"], 5)
        self.assertIn("التشابه الجيبي", body["results"][0]["text"])

    def test_zero_norm_chunk_and_query_vectors_handled_safely(self) -> None:
        chunks = (
            DocumentChunk(0, 1, "Zero norm chunk.", 5, (0.0, 0.0, 0.0)),
            DocumentChunk(1, 2, "Valid vector chunk.", 5, (1.0, 0.0, 0.0)),
        )
        _seed_document(self.app, doc_id="zero-doc", chunks=chunks)

        with patch(
            "backend.app.services.retrieval.generate_embeddings",
            new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
        ):
            res = self.client.post(
                "/api/retrieval/search",
                json={"question": "Find valid chunk", "document_id": "zero-doc"},
            )
        self.assertEqual(res.status_code, 200)
        results = res.json()["results"]
        self.assertEqual(results[0]["chunk_index"], 1)
        self.assertEqual(results[1]["chunk_index"], 0)
        self.assertEqual(results[1]["similarity_score"], 0.0)

        # Zero-norm query vector also returns safely without ZeroDivisionError
        with patch(
            "backend.app.services.retrieval.generate_embeddings",
            new=AsyncMock(return_value=[(0.0, 0.0, 0.0)]),
        ):
            res_zero_q = self.client.post(
                "/api/retrieval/search",
                json={"question": "Zero query vector test", "document_id": "zero-doc"},
            )
        self.assertEqual(res_zero_q.status_code, 200)
        self.assertEqual(res_zero_q.json()["results"][0]["similarity_score"], 0.0)

    def test_empty_or_whitespace_question_rejected(self) -> None:
        _seed_document(
            self.app,
            doc_id="doc1",
            chunks=(DocumentChunk(0, 1, "Sample text.", 4, (1.0, 0.0)),),
        )
        for bad_q in ("", "   \n\t  "):
            res = self.client.post(
                "/api/retrieval/search",
                json={"question": bad_q, "document_id": "doc1"},
            )
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.json()["detail"]["error_code"], "EMPTY_QUESTION")

    def test_missing_active_document_and_invalid_document_id(self) -> None:
        res_missing = self.client.post(
            "/api/retrieval/search",
            json={"question": "Any question?", "document_id": "doc1"},
        )
        self.assertEqual(res_missing.status_code, 404)
        self.assertEqual(res_missing.json()["detail"]["error_code"], "NO_ACTIVE_DOCUMENT")

        _seed_document(
            self.app,
            doc_id="doc-active",
            chunks=(DocumentChunk(0, 1, "Sample text.", 4, (1.0, 0.0)),),
        )
        res_empty_id = self.client.post(
            "/api/retrieval/search",
            json={"question": "Any question?", "document_id": "   "},
        )
        self.assertEqual(res_empty_id.status_code, 400)
        self.assertEqual(res_empty_id.json()["detail"]["error_code"], "INVALID_DOCUMENT_ID")

        res_wrong_id = self.client.post(
            "/api/retrieval/search",
            json={"question": "Any question?", "document_id": "wrong-id"},
        )
        self.assertEqual(res_wrong_id.status_code, 404)
        self.assertEqual(res_wrong_id.json()["detail"]["error_code"], "DOCUMENT_NOT_FOUND")

    def test_invalid_or_mismatched_embedding_dimensions(self) -> None:
        chunks = (DocumentChunk(0, 1, "Two-dim chunk", 4, (1.0, 0.0)),)
        _seed_document(self.app, doc_id="dim-doc", chunks=chunks)

        # Query vector has 3 dimensions while stored chunk has 2
        with patch(
            "backend.app.services.retrieval.generate_embeddings",
            new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
        ):
            res = self.client.post(
                "/api/retrieval/search",
                json={"question": "Dimension test", "document_id": "dim-doc"},
            )
        self.assertEqual(res.status_code, 422)
        self.assertEqual(res.json()["detail"]["error_code"], "EMBEDDING_DIMENSION_MISMATCH")

        # Non-finite query vector from Ollama
        with patch(
            "backend.app.services.retrieval.generate_embeddings",
            new=AsyncMock(return_value=[(math.nan, 0.0)]),
        ):
            res_nan = self.client.post(
                "/api/retrieval/search",
                json={"question": "NaN test", "document_id": "dim-doc"},
            )
        self.assertEqual(res_nan.status_code, 502)
        self.assertEqual(res_nan.json()["detail"]["error_code"], "INVALID_EMBEDDING_VECTOR")

    def test_ollama_embedding_service_failure_handled_gracefully(self) -> None:
        _seed_document(
            self.app,
            doc_id="err-doc",
            chunks=(DocumentChunk(0, 1, "Sample", 3, (1.0, 0.0)),),
        )
        failing = AsyncMock(
            side_effect=EmbeddingServiceError(
                status_code=503,
                error_code="OLLAMA_UNREACHABLE",
                message="Ollama service offline",
            )
        )
        with patch("backend.app.services.retrieval.generate_embeddings", new=failing):
            res = self.client.post(
                "/api/retrieval/search",
                json={"question": "Will this fail gracefully?", "document_id": "err-doc"},
            )
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["detail"]["error_code"], "OLLAMA_UNREACHABLE")

    def test_top_k_limits_and_invalid_values(self) -> None:
        chunks = tuple(
            DocumentChunk(i, i + 1, f"Chunk {i}", 4, (1.0, float(i) * 0.1))
            for i in range(7)
        )
        _seed_document(self.app, doc_id="topk-doc", chunks=chunks)

        with patch(
            "backend.app.services.retrieval.generate_embeddings",
            new=AsyncMock(return_value=[(1.0, 0.0)]),
        ):
            # Default top_k = 5
            res_default = self.client.post(
                "/api/retrieval/search",
                json={"question": "Default k", "document_id": "topk-doc"},
            )
            self.assertEqual(res_default.status_code, 200)
            self.assertEqual(len(res_default.json()["results"]), 5)

            # Explicit top_k = 2
            res_two = self.client.post(
                "/api/retrieval/search",
                json={"question": "Top 2", "document_id": "topk-doc", "top_k": 2},
            )
            self.assertEqual(res_two.status_code, 200)
            self.assertEqual(len(res_two.json()["results"]), 2)

        # Invalid out-of-range top_k values
        for bad_k in (0, -3, 21):
            res_bad = self.client.post(
                "/api/retrieval/search",
                json={"question": "Bad k", "document_id": "topk-doc", "top_k": bad_k},
            )
            self.assertEqual(res_bad.status_code, 400)
            self.assertEqual(res_bad.json()["detail"]["error_code"], "INVALID_TOP_K")

        # Invalid type (boolean / string) rejected by StrictInt validation
        res_bool = self.client.post(
            "/api/retrieval/search",
            json={"question": "Bool k", "document_id": "topk-doc", "top_k": True},
        )
        self.assertEqual(res_bool.status_code, 422)


if __name__ == "__main__":
    unittest.main()
