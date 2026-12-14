"""Page-aware text chunker with approximate bilingual (Arabic/English) token sizing."""

from dataclasses import dataclass
import math
import re
from typing import Sequence

from backend.app.services.document_store import ExtractedPage


_PARAGRAPH_SPLIT_RE = re.compile(r"\n\s*\n+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?؟؛])\s+|\n+")


@dataclass(frozen=True)
class TextChunk:
    """Intermediate chunk produced prior to embedding generation."""

    chunk_index: int
    page_number: int
    text: str
    estimated_tokens: int


def _is_arabic_char(ch: str) -> bool:
    """Return True if ch lies within standard Arabic Unicode blocks."""
    code = ord(ch)
    return (
        0x0600 <= code <= 0x06FF
        or 0x0750 <= code <= 0x077F
        or 0x08A0 <= code <= 0x08FF
        or 0xFB50 <= code <= 0xFDFF
        or 0xFE70 <= code <= 0xFEFF
    )


def estimate_tokens(text: str) -> int:
    """Approximate token count for English and Arabic text without an external BPE tokenizer.

    Approximation rationale:
    - Latin/ASCII text averages ~4.0 non-whitespace characters per BPE token.
    - Arabic script typically decomposes into more BPE tokens per character (~2.2 chars/token).
    This is an explicit heuristic approximation, not an exact qwen3-embedding BPE count.
    """
    stripped = text.strip()
    if not stripped:
        return 0

    arabic_chars = 0
    other_non_space = 0
    for ch in stripped:
        if ch.isspace():
            continue
        if _is_arabic_char(ch):
            arabic_chars += 1
        else:
            other_non_space += 1

    approx = (arabic_chars / 2.2) + (other_non_space / 4.0)
    return max(1, math.ceil(approx))


def _split_oversized_word(word: str, max_tokens: int) -> list[str]:
    """Slice a single unbroken token/string so each slice fits max_tokens."""
    if estimate_tokens(word) <= max_tokens:
        return [word]

    pieces: list[str] = []
    start = 0
    n = len(word)
    while start < n:
        # Conservative step size (~2 chars per token for worst-case Arabic)
        end = min(n, start + max(1, max_tokens * 2))
        while end > start + 1 and estimate_tokens(word[start:end]) > max_tokens:
            end -= 1
        pieces.append(word[start:end])
        start = end
    return pieces


def _split_by_words(text: str, max_tokens: int) -> list[str]:
    """Split a long sentence into word-aligned segments fitting max_tokens."""
    words = text.split()
    if not words:
        return []

    segments: list[str] = []
    current_words: list[str] = []

    for word in words:
        for sub_word in _split_oversized_word(word, max_tokens):
            candidate = " ".join([*current_words, sub_word])
            if current_words and estimate_tokens(candidate) > max_tokens:
                segments.append(" ".join(current_words))
                current_words = [sub_word]
            else:
                current_words.append(sub_word)

    if current_words:
        segments.append(" ".join(current_words))
    return segments


def _split_into_units(text: str, max_tokens: int) -> list[str]:
    """Split page text preferring paragraph, then sentence, then word boundaries."""
    paragraphs = [p.strip() for p in _PARAGRAPH_SPLIT_RE.split(text.strip()) if p.strip()]
    units: list[str] = []

    for paragraph in paragraphs:
        if estimate_tokens(paragraph) <= max_tokens:
            units.append(paragraph)
            continue

        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(paragraph) if s.strip()]
        for sentence in sentences:
            if estimate_tokens(sentence) <= max_tokens:
                units.append(sentence)
            else:
                units.extend(_split_by_words(sentence, max_tokens))

    return units


def _build_overlap_tail(chunk_text: str, overlap_tokens: int, max_tokens: int) -> str:
    """Extract trailing sentences or words up to overlap_tokens and max_tokens."""
    budget = min(overlap_tokens, max_tokens)
    if budget <= 0 or not chunk_text.strip():
        return ""

    # Prefer whole trailing sentences when they fit within the overlap budget
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(chunk_text.strip()) if s.strip()]
    if len(sentences) > 1:
        selected: list[str] = []
        for sentence in reversed(sentences):
            candidate = " ".join([sentence, *selected])
            if estimate_tokens(candidate) <= budget:
                selected.insert(0, sentence)
            else:
                break
        if selected:
            return " ".join(selected)

    # Fallback to trailing words within budget
    words = chunk_text.split()
    tail_words: list[str] = []
    for word in reversed(words):
        candidate = " ".join([word, *tail_words])
        if estimate_tokens(candidate) <= budget:
            tail_words.insert(0, word)
        else:
            break
    return " ".join(tail_words)


def chunk_page_text(
    page_text: str,
    page_number: int,
    *,
    target_tokens: int = 500,
    overlap_tokens: int = 80,
    start_chunk_index: int = 0,
) -> list[TextChunk]:
    """Chunk a single page's text without mixing content from other pages."""
    if target_tokens <= 0:
        raise ValueError("target_tokens must be positive")
    if overlap_tokens < 0 or overlap_tokens >= target_tokens:
        raise ValueError("overlap_tokens must be >= 0 and < target_tokens")

    cleaned = page_text.strip()
    if not cleaned:
        return []

    units = _split_into_units(cleaned, target_tokens)
    if not units:
        return []

    chunks: list[TextChunk] = []
    current_units: list[str] = []
    next_index = start_chunk_index

    for unit in units:
        if not current_units:
            current_units = [unit]
            continue

        candidate = "\n\n".join([*current_units, unit])
        if estimate_tokens(candidate) <= target_tokens:
            current_units.append(unit)
            continue

        emitted_text = "\n\n".join(current_units)
        chunks.append(
            TextChunk(
                chunk_index=next_index,
                page_number=page_number,
                text=emitted_text,
                estimated_tokens=estimate_tokens(emitted_text),
            )
        )
        next_index += 1

        unit_tokens = estimate_tokens(unit)
        max_overlap_budget = max(0, target_tokens - unit_tokens - 1)
        overlap_text = _build_overlap_tail(
            emitted_text,
            overlap_tokens=overlap_tokens,
            max_tokens=max_overlap_budget,
        )
        current_units = [overlap_text, unit] if overlap_text else [unit]

    if current_units:
        final_text = "\n\n".join(current_units)
        chunks.append(
            TextChunk(
                chunk_index=next_index,
                page_number=page_number,
                text=final_text,
                estimated_tokens=estimate_tokens(final_text),
            )
        )

    return chunks


def chunk_document_pages(
    pages: Sequence[ExtractedPage],
    *,
    target_tokens: int = 500,
    overlap_tokens: int = 80,
) -> list[TextChunk]:
    """Chunk each extracted PDF page independently while preserving original page numbers."""
    all_chunks: list[TextChunk] = []
    next_index = 0

    for page in pages:
        page_chunks = chunk_page_text(
            page.text,
            page.page_number,
            target_tokens=target_tokens,
            overlap_tokens=overlap_tokens,
            start_chunk_index=next_index,
        )
        all_chunks.extend(page_chunks)
        next_index += len(page_chunks)

    return all_chunks
