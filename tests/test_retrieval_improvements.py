"""Tests for retrieval improvements: section-aware chunking, heading cleanup,
Arabic query instruction, and summary coverage selection.

All tests are hermetic (Ollama mocked) and use synthetic fixtures only.
"""

import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pymupdf
from fastapi.testclient import TestClient

from backend.app.core.config import Settings, get_settings
from backend.app.main import create_app
from backend.app.services.answer_generator import (
    _is_summary_query,
    _select_summary_chunks,
)
from backend.app.services.chunker import chunk_document_pages, chunk_page_text
from backend.app.services.document_store import (
    DocumentChunk,
    ExtractedPage,
    StoredDocument,
)
from backend.app.services.pdf_extractor import _collapse_letter_spaced_line
from backend.app.services.retrieval import _build_query_embed_text, retrieve_relevant_chunks


CV_PAGE_TEXT = """Jane Doe
Software Engineer
CONTACT
EMAIL
jane@example.com
PHONE
+1 555 0100
TECHNICAL SKILLS
Backend
Python FastAPI PostgreSQL Redis Docker Git
Frontend
Flutter Dart JavaScript
EDUCATION
BSc Computer Science
Example University 2020 - 2024
SUMMARY
Backend engineer with experience in APIs and databases.
EXPERIENCE
Software Engineer at Acme 2022 - Present
Built REST APIs and data pipelines for clients.
KEY PROJECTS
AlphaApp
Built a mobile app with offline sync and realtime features for field teams.
BetaApp
Built an ecommerce backend with payments and admin dashboard."""


def _seed_document(app, *, doc_id: str, chunks: tuple[DocumentChunk, ...]) -> None:
    doc = StoredDocument(
        document_id=doc_id,
        filename="fixture.pdf",
        size_bytes=1024,
        page_count=max((c.page_number for c in chunks), default=1),
        pages=(ExtractedPage(page_number=1, text="placeholder"),),
        chunks=chunks,
        embedding_model="qwen3-embedding:0.6b",
    )
    app.state.document_store.set_current(doc)
    return doc


def _make_cv_pdf_bytes() -> bytes:
    """Multi-section CV-like PDF with a letter-spaced CONTACT heading."""
    lines = [
        "Jane Doe",
        "Software Engineer",
        "C O N T A C T",
        "EMAIL",
        "jane@example.com",
        "TECHNICAL SKILLS",
        "Python FastAPI PostgreSQL Redis Docker Git",
        "EDUCATION",
        "Example University 2020 - 2024",
        "BSc Computer Science degree",
        "EXPERIENCE",
        "Built REST APIs at Acme for clients.",
        "Led API design and delivery.",
    ]
    doc = pymupdf.open()
    page = doc.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line)
        y += 18
    try:
        return doc.tobytes()
    finally:
        doc.close()


class TestLetterSpacedHeadings(unittest.TestCase):
    def test_collapses_spaced_headings_and_preserves_prose(self) -> None:
        self.assertEqual(_collapse_letter_spaced_line("C O N T A C T"), "CONTACT")
        self.assertEqual(
            _collapse_letter_spaced_line("T E C H N I C A L   S K I L L S"),
            "TECHNICAL SKILLS",
        )
        self.assertEqual(_collapse_letter_spaced_line("E D U C AT I O N"), "EDUCATION")
        # Ordinary prose and mixed-case lines must stay untouched.
        self.assertEqual(
            _collapse_letter_spaced_line("Backend Software Engineer"),
            "Backend Software Engineer",
        )
        self.assertEqual(
            _collapse_letter_spaced_line("The quick brown fox jumps over."),
            "The quick brown fox jumps over.",
        )
        # Two-letter acronyms are not letter-spaced headings.
        self.assertEqual(_collapse_letter_spaced_line("AI ML CV"), "AI ML CV")
        self.assertEqual(
            _collapse_letter_spaced_line("المهارات التقنية"), "المهارات التقنية"
        )


class TestSectionAwareChunking(unittest.TestCase):
    def test_name_and_contact_stay_in_one_focused_chunk(self) -> None:
        chunks = chunk_page_text(CV_PAGE_TEXT, 1, target_tokens=200, overlap_tokens=30)
        self.assertGreaterEqual(len(chunks), 4)
        for chunk in chunks:
            self.assertLessEqual(chunk.estimated_tokens, 200)
            self.assertGreaterEqual(chunk.estimated_tokens, 12)

        header_chunks = [
            c for c in chunks if "Jane Doe" in c.text and "jane@example.com" in c.text
        ]
        self.assertEqual(len(header_chunks), 1)
        self.assertEqual(header_chunks[0].section, "Contact")
        # No other section's chunk may contain the email (no cross-section bleed).
        for chunk in chunks:
            if chunk is not header_chunks[0]:
                self.assertNotIn("jane@example.com", chunk.text)

    def test_sections_detected_and_facts_grouped(self) -> None:
        chunks = chunk_page_text(CV_PAGE_TEXT, 1, target_tokens=200, overlap_tokens=30)
        sections = {c.section for c in chunks}
        self.assertTrue(
            {"Contact", "Technical Skills", "Education", "Experience", "Key Projects"}
            <= sections
        )

        skills_chunk = next(c for c in chunks if c.section == "Technical Skills")
        self.assertIn("Python", skills_chunk.text)
        self.assertIn("FastAPI", skills_chunk.text)

        education_chunk = next(c for c in chunks if c.section == "Education")
        self.assertIn("Example University", education_chunk.text)
        self.assertNotIn("Built REST APIs", education_chunk.text)

        projects_text = "\n".join(c.text for c in chunks if c.section == "Key Projects")
        self.assertIn("AlphaApp", projects_text)
        self.assertIn("offline sync", projects_text)
        self.assertIn("BetaApp", projects_text)

    def test_pages_never_combine_at_smaller_target(self) -> None:
        chunks = chunk_document_pages(
            [
                ExtractedPage(page_number=2, text="Page two marker BRAVO."),
                ExtractedPage(page_number=4, text="Page four marker DELTA."),
            ],
            target_tokens=200,
            overlap_tokens=30,
        )
        self.assertEqual([c.page_number for c in chunks], [2, 4])
        self.assertIn("BRAVO", chunks[0].text)
        self.assertNotIn("DELTA", chunks[0].text)
        self.assertIn("DELTA", chunks[1].text)

    def test_tiny_tail_chunk_is_rebalanced(self) -> None:
        sentences = " ".join(
            f"Sentence {i} describes indexing step number {i} in detail here."
            for i in range(1, 22)
        )
        chunks = chunk_page_text(sentences, 1, target_tokens=200, overlap_tokens=30)
        self.assertGreaterEqual(len(chunks), 2)
        for chunk in chunks:
            self.assertLessEqual(chunk.estimated_tokens, 200)
            self.assertGreaterEqual(chunk.estimated_tokens, 40)

    def test_arabic_section_headings_detected(self) -> None:
        arabic_page = (
            "الملخص\n"
            "مهندس برمجيات متخصص في بناء الأنظمة المحلية وأنظمة البحث الدلالي.\n"
            "المهارات\n"
            "لديه خبرة في بايثون وبناء الواجهات البرمجية وقواعد البيانات.\n"
            "التعليم\n"
            "درجة البكالوريوس في علوم الحاسوب من جامعة مثال."
        )
        chunks = chunk_page_text(arabic_page, 1, target_tokens=200, overlap_tokens=30)
        sections = {c.section for c in chunks}
        self.assertIn("المهارات", sections)
        for chunk in chunks:
            self.assertLessEqual(chunk.estimated_tokens, 200)
        skills_chunks = [c for c in chunks if c.section == "المهارات"]
        self.assertTrue(skills_chunks)
        self.assertIn("بايثون", skills_chunks[0].text)


class TestArabicQueryInstruction(unittest.TestCase):
    def test_prefix_applies_only_to_arabic(self) -> None:
        settings = Settings()
        self.assertEqual(
            _build_query_embed_text("What is the name?", settings), "What is the name?"
        )
        arabic_embedded = _build_query_embed_text("ما اسم صاحب السيرة؟", settings)
        self.assertTrue(arabic_embedded.startswith("Instruct:"))
        self.assertTrue(arabic_embedded.endswith("ما اسم صاحب السيرة؟"))

        disabled = Settings(arabic_query_instruction="")
        self.assertEqual(
            _build_query_embed_text("ما اسم صاحب السيرة؟", disabled),
            "ما اسم صاحب السيرة؟",
        )

    def test_retrieval_embeds_prefixed_arabic_but_echoes_original(self) -> None:
        chunk = DocumentChunk(0, 1, "Name header text.", 5, (1.0, 0.0), section="Contact")
        doc = StoredDocument(
            document_id="doc-ar-q",
            filename="fixture.pdf",
            size_bytes=10,
            page_count=1,
            pages=(ExtractedPage(page_number=1, text="placeholder"),),
            chunks=(chunk,),
            embedding_model="qwen3-embedding:0.6b",
        )
        captured: list[list[str]] = []

        async def fake_embed(texts, _settings, client=None):
            captured.append(list(texts))
            return [(1.0, 0.0)]

        async def run(question: str) -> dict:
            with patch(
                "backend.app.services.retrieval.generate_embeddings",
                new=AsyncMock(side_effect=fake_embed),
            ):
                return await retrieve_relevant_chunks(
                    question=question,
                    document_id="doc-ar-q",
                    document=doc,
                    settings=Settings(),
                )

        en_body = asyncio.run(run("What is the name?"))
        self.assertEqual(captured[-1], ["What is the name?"])
        self.assertEqual(en_body["question"], "What is the name?")

        ar_body = asyncio.run(run("ما اسم صاحب السيرة؟"))
        self.assertTrue(captured[-1][0].startswith("Instruct:"))
        self.assertEqual(ar_body["question"], "ما اسم صاحب السيرة؟")
        self.assertEqual(ar_body["results"][0]["section"], "Contact")


class TestSummaryIntentAndSelection(unittest.TestCase):
    def test_summary_intent_detection_bilingual(self) -> None:
        self.assertTrue(_is_summary_query("Summarize the key points in this document."))
        self.assertTrue(_is_summary_query("Give me an overview of this file."))
        self.assertTrue(_is_summary_query("لخّص النقاط الرئيسية في هذا المستند."))
        self.assertTrue(_is_summary_query("ما ملخص هذا المستند؟"))
        self.assertFalse(_is_summary_query("What is the email address?"))
        self.assertFalse(_is_summary_query("ما اسم صاحب السيرة الذاتية؟"))

    def test_selection_prefers_section_diversity_within_budget(self) -> None:
        ranked = [
            {"chunk_index": 0, "page_number": 1, "text": "skills A " * 5, "similarity_score": 0.9, "section": "Technical Skills"},
            {"chunk_index": 1, "page_number": 1, "text": "skills B " * 5, "similarity_score": 0.85, "section": "Technical Skills"},
            {"chunk_index": 2, "page_number": 2, "text": "contact info here", "similarity_score": 0.6, "section": "Contact"},
            {"chunk_index": 3, "page_number": 3, "text": "project details here", "similarity_score": 0.5, "section": "Key Projects"},
            {"chunk_index": 4, "page_number": 3, "text": "more skills text", "similarity_score": 0.4, "section": "Technical Skills"},
        ]
        selected = _select_summary_chunks(ranked, max_chunks=3, max_chars=100000)
        self.assertEqual([c["chunk_index"] for c in selected], [0, 2, 3])
        self.assertEqual(
            {c["section"] for c in selected},
            {"Technical Skills", "Contact", "Key Projects"},
        )

        budgeted = _select_summary_chunks(ranked, max_chunks=10, max_chars=30)
        self.assertLessEqual(sum(len(c["text"]) for c in budgeted), 30 + len(ranked[0]["text"]))


class TestChatSummaryCoverageAndGates(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app()
        self.client = TestClient(self.app)

    def test_summary_answer_covers_multiple_sections_with_citations(self) -> None:
        chunks = (
            DocumentChunk(0, 2, "Contact: jane@example.com and +1 555 0100.", 9, (0.80, 0.60, 0.0), section="Contact"),
            DocumentChunk(1, 3, "Skills: Python FastAPI PostgreSQL Docker.", 9, (0.99, 0.10, 0.0), section="Technical Skills"),
            DocumentChunk(2, 3, "More skills: Redis Git Ubuntu Bash tools.", 9, (0.97, 0.20, 0.0), section="Technical Skills"),
            DocumentChunk(3, 5, "Project AlphaApp shipped with offline sync.", 9, (0.70, 0.70, 0.0), section="Key Projects"),
            DocumentChunk(4, 7, "Education: Example University BSc Computer Science.", 10, (0.60, 0.80, 0.0), section="Education"),
        )
        _seed_document(self.app, doc_id="sum-doc", chunks=chunks)

        captured: list = []

        async def fake_chat(messages, _settings, client=None):
            captured.append(messages)
            return "Jane Doe is a backend engineer skilled in Python and FastAPI."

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
            res = self.client.post(
                "/api/chat/ask",
                json={"question": "Summarize the key points in this document.", "document_id": "sum-doc"},
            )

        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "answered")
        self.assertEqual(body["retrieval"]["selection_mode"], "summary_coverage")
        self.assertLessEqual(len(body["sources"]), get_settings().summary_max_chunks)
        self.assertEqual(
            {s["section"] for s in body["sources"]},
            {"Contact", "Technical Skills", "Key Projects", "Education"},
        )
        pages_by_section = {s["section"]: s["page_number"] for s in body["sources"]}
        self.assertEqual(pages_by_section["Contact"], 2)
        self.assertEqual(pages_by_section["Education"], 7)
        # The duplicate-section (second Skills) chunk is not needed in prompt.
        prompt = captured[0][1]["content"]
        self.assertIn("jane@example.com", prompt)
        self.assertIn("Example University", prompt)

    def test_irrelevant_arabic_question_never_reaches_llm(self) -> None:
        chunks = (
            DocumentChunk(0, 1, "Python FastAPI PostgreSQL skills list.", 8, (0.0, 1.0, 0.0), section="Technical Skills"),
        )
        _seed_document(self.app, doc_id="irr-doc", chunks=chunks)
        mock_chat = AsyncMock(return_value="hallucinated answer")
        with (
            patch(
                "backend.app.services.retrieval.generate_embeddings",
                new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
            ),
            patch(
                "backend.app.services.answer_generator.request_ollama_chat",
                new=mock_chat,
            ),
        ):
            res = self.client.post(
                "/api/chat/ask",
                json={"question": "ما هي عاصمة فرنسا وعدد سكانها؟", "document_id": "irr-doc"},
            )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "insufficient_information")
        self.assertEqual(body["sources"], [])
        self.assertEqual(body["retrieval"]["selection_mode"], "threshold")
        mock_chat.assert_not_awaited()

    def test_english_question_on_arabic_seeded_chunks_ranks_correct_section(self) -> None:
        chunks = (
            DocumentChunk(0, 1, "مقدمة عامة عن النظام.", 6, (0.05, 1.0, 0.0), section="مقدمة"),
            DocumentChunk(1, 2, "المهارات: بايثون وبناء الواجهات البرمجية.", 8, (0.98, 0.05, 0.0), section="المهارات"),
        )
        _seed_document(self.app, doc_id="ar-seed", chunks=chunks)
        with patch(
            "backend.app.services.retrieval.generate_embeddings",
            new=AsyncMock(return_value=[(1.0, 0.0, 0.0)]),
        ):
            res = self.client.post(
                "/api/retrieval/search",
                json={"question": "What programming skills are listed?", "document_id": "ar-seed"},
            )
        self.assertEqual(res.status_code, 200)
        results = res.json()["results"]
        self.assertEqual(results[0]["chunk_index"], 1)
        self.assertEqual(results[0]["section"], "المهارات")
        self.assertEqual(results[0]["page_number"], 2)


class TestUploadSectionedFixture(unittest.TestCase):
    def test_upload_cleans_headings_and_groups_header_facts(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        app = create_app(
            Settings(chat_db_path=str(Path(temp_dir.name) / "chat.sqlite3"))
        )
        client = TestClient(app)

        async def fake_embed(texts, _settings):
            return [(0.1 * (i + 1), 0.2, 0.3) for i in range(len(texts))]

        with patch(
            "backend.app.api.documents.generate_embeddings",
            new=AsyncMock(side_effect=fake_embed),
        ):
            res = client.post(
                "/api/documents/upload",
                files={"file": ("jane_cv.pdf", _make_cv_pdf_bytes(), "application/pdf")},
            )

        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertGreaterEqual(body["chunk_count"], 3)
        extracted_text = body["pages"][0]["text"]
        self.assertIn("CONTACT", extracted_text)
        self.assertNotIn("C O N T A C T", extracted_text)

        stored = app.state.document_store.get_current()
        self.assertIsNotNone(stored)
        for chunk in stored.chunks:
            # First chunk may carry the small document-context prefix.
            self.assertLessEqual(chunk.estimated_tokens, 250)
        header_chunks = [
            c
            for c in stored.chunks
            if "Jane Doe" in c.text and "jane@example.com" in c.text
        ]
        self.assertEqual(len(header_chunks), 1)
        self.assertEqual(header_chunks[0].page_number, 1)


if __name__ == "__main__":
    unittest.main()
