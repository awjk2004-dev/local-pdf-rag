"""Page-aware, section-aware text chunker with approximate bilingual token sizing.

Chunking strategy (v2):
- Recognize section headings (bilingual lexicon + generic ALL-CAPS / colon /
  standalone Arabic headings) so each chunk stays attached to its section.
- Pack chunks to a smaller target (~200 tokens by default) so short facts
  (name, email) are not diluted inside huge heterogeneous chunks.
- Overlap is only carried within the same section, never across a heading.
- Tiny leading sections (e.g. name + job title before the CONTACT heading)
  are merged into the following section as its header context, so the name
  and contact details stay together.
- A tiny tail chunk at the end of a section is merged or rebalanced with its
  predecessor instead of being emitted as a useless fragment.
"""

from dataclasses import dataclass, field, replace
import math
import re
from typing import Sequence

from backend.app.services.document_store import ExtractedPage


_PARAGRAPH_SPLIT_RE = re.compile(r"\n\s*\n+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?؟؛])\s+|\n+")
_TASHKEEL_RE = re.compile(r"[ً-ٰٟ]")
_ARABIC_NORMALIZE_TABLE = str.maketrans({"إ": "ا", "أ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"})


@dataclass(frozen=True)
class TextChunk:
    """Intermediate chunk produced prior to embedding generation."""

    chunk_index: int
    page_number: int
    text: str
    estimated_tokens: int
    section: str = ""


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


# --- Section / heading detection -------------------------------------------

def _normalize_heading_key(text: str) -> str:
    """Spaceless, punctuation-free, Arabic-normalized key for heading matching."""
    cleaned = _TASHKEEL_RE.sub("", text)
    cleaned = cleaned.translate(_ARABIC_NORMALIZE_TABLE)
    cleaned = re.sub(r"[^0-9A-Za-z؀-ۿ]", "", cleaned)
    return cleaned.upper()


_EN_HEADINGS = {
    "CONTACT": "Contact",
    "CONTACTINFORMATION": "Contact",
    "CONTACTDETAILS": "Contact",
    "PERSONALINFORMATION": "Personal Information",
    "TECHNICALSKILLS": "Technical Skills",
    "SKILLS": "Skills",
    "CORECOMPETENCIES": "Skills",
    "EXPERTISE": "Skills",
    "EDUCATION": "Education",
    "EDUCATIONALBACKGROUND": "Education",
    "QUALIFICATIONS": "Education",
    "LANGUAGES": "Languages",
    "LANGUAGEPROFICIENCY": "Languages",
    "SUMMARY": "Summary",
    "PROFESSIONALSUMMARY": "Summary",
    "ABOUTME": "Summary",
    "PROFILE": "Summary",
    "OBJECTIVE": "Objective",
    "EXPERIENCE": "Experience",
    "WORKEXPERIENCE": "Experience",
    "EMPLOYMENTHISTORY": "Experience",
    "PROFESSIONALEXPERIENCE": "Experience",
    "KEYPROJECTS": "Key Projects",
    "PROJECTS": "Projects",
    "PERSONALPROJECTS": "Projects",
    "PORTFOLIO": "Projects",
    "CERTIFICATIONS": "Certifications",
    "CERTIFICATES": "Certifications",
    "ACHIEVEMENTS": "Achievements",
    "AWARDS": "Awards",
    "PUBLICATIONS": "Publications",
    "INTERESTS": "Interests",
    "REFERENCES": "References",
    "INTRODUCTION": "Introduction",
    "BACKGROUND": "Background",
}

_AR_HEADINGS_RAW = [
    "معلومات الاتصال",
    "بيانات الاتصال",
    "الاتصال",
    "الملف الشخصي",
    "النبذة الشخصية",
    "نبذة عني",
    "الملخص",
    "الهدف",
    "المهارات التقنية",
    "المهارات",
    "الكفاءات",
    "التعليم",
    "المؤهلات الدراسية",
    "المؤهلات",
    "اللغات",
    "الخبرة العملية",
    "الخبرة",
    "خبراتي",
    "المشاريع الرئيسية",
    "المشاريع الشخصية",
    "المشاريع",
    "الشهادات",
    "الدورات",
    "الإنجازات",
    "الجوائز",
    "الاهتمامات",
    "المراجع",
    "المقدمة",
    "الخلفية",
]

_HEADING_LEXICON: dict[str, str] = dict(_EN_HEADINGS)
for _ar_title in _AR_HEADINGS_RAW:
    _HEADING_LEXICON[_normalize_heading_key(_ar_title)] = _ar_title


@dataclass
class _Section:
    """A heading-delimited region of a page prior to packing into chunks."""

    heading: str | None
    prefix: str = ""
    body_lines: list[str] = field(default_factory=list)


def _detect_heading(
    line: str,
    *,
    has_next_content: bool,
    prev_blank: bool,
    next_blank: bool,
) -> str | None:
    """Return the canonical section title if `line` looks like a heading."""
    stripped = line.strip()
    if not stripped or len(stripped) > 80 or not has_next_content:
        return None
    if stripped[-1] in ".!?؟؛…":
        return None

    has_colon = stripped.endswith(":")
    candidate = stripped[:-1].rstrip() if has_colon else stripped
    if not candidate:
        return None
    words = candidate.split()
    if len(words) > 7:
        return None

    key = _normalize_heading_key(candidate)
    if key in _HEADING_LEXICON:
        return _HEADING_LEXICON[key]

    if len(candidate) > 70:
        return None
    # Generic ALL-CAPS multi-word heading, e.g. "FLAGSHIP PROJECT".
    # Purely alphabetic tokens only, so list fragments like "PHP 8" stay body text.
    if candidate.isupper() and len(words) >= 2 and all(word.isalpha() for word in words):
        return candidate
    # Generic short heading ending with a colon, e.g. "Skills:" / "المهارات:".
    if has_colon and len(words) <= 5:
        return candidate
    # Standalone Arabic heading separated from body text by a blank line.
    if (
        any(_is_arabic_char(ch) for ch in candidate)
        and len(words) <= 5
        and (prev_blank or next_blank)
    ):
        return candidate
    return None


def _split_sections(text: str) -> list[_Section]:
    """Split page text into heading-delimited sections, preserving empty ones for cleanup."""
    lines = text.splitlines()
    sections: list[_Section] = []
    current = _Section(heading=None)

    for index, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        heading: str | None = None
        if stripped:
            heading = _detect_heading(
                stripped,
                has_next_content=any(line.strip() for line in lines[index + 1 :]),
                prev_blank=index == 0 or not lines[index - 1].strip(),
                next_blank=index == len(lines) - 1 or not lines[index + 1].strip(),
            )
        if heading is not None:
            sections.append(current)
            current = _Section(heading=heading)
            continue
        current.body_lines.append(raw_line)
    sections.append(current)

    # Drop body-less sections, preserving their heading text for a neighbour.
    cleaned: list[_Section] = []
    pending_prefix: list[str] = []
    for section in sections:
        body_text = "\n".join(section.body_lines).strip()
        if not body_text:
            if section.heading:
                pending_prefix.append(section.heading)
            continue
        if pending_prefix:
            prefix_parts = [*pending_prefix, section.prefix] if section.prefix else pending_prefix
            section.prefix = "\n".join(part for part in prefix_parts if part.strip())
            pending_prefix = []
        cleaned.append(section)
    if pending_prefix:
        text_line = "\n".join(pending_prefix)
        if cleaned:
            cleaned[-1].body_lines.append(text_line)
        else:
            cleaned.append(_Section(heading=None, body_lines=[text_line]))
    if not cleaned and text.strip():
        cleaned.append(_Section(heading=None, body_lines=[text]))
    return cleaned


def _merge_tiny_sections(sections: list[_Section], target_tokens: int) -> list[_Section]:
    """Merge fragment-sized sections into a neighbour, keeping real sections.

    A tiny leading preamble (name + job title before the first heading)
    becomes the following section's prefix so header facts stay together; a
    tiny trailing section folds into its predecessor. Headed middle sections
    are real sections even when short (e.g. Languages), so they only merge
    when they are fragment-sized.
    """
    min_tokens = max(15, int(target_tokens * 0.12))
    fragment_tokens = max(10, int(target_tokens * 0.05))
    sections = list(sections)
    changed = True
    while changed and len(sections) > 1:
        changed = False
        for index, section in enumerate(sections):
            body_est = estimate_tokens(section.prefix) + estimate_tokens(
                "\n".join(section.body_lines)
            )
            is_preamble = index == 0 and section.heading is None
            limit = min_tokens if is_preamble else fragment_tokens
            if body_est >= limit:
                continue
            if index > 0:
                previous = sections[index - 1]
                if section.heading:
                    previous.body_lines.append(section.heading)
                if section.prefix.strip():
                    previous.body_lines.append(section.prefix.strip())
                previous.body_lines.extend(section.body_lines)
            else:
                following = sections[index + 1]
                parts = [
                    part
                    for part in (
                        section.prefix.strip(),
                        section.heading or "",
                        "\n".join(section.body_lines).strip(),
                    )
                    if part
                ]
                merged_prefix = "\n".join(parts)
                following.prefix = (
                    f"{merged_prefix}\n{following.prefix}" if following.prefix else merged_prefix
                )
            del sections[index]
            changed = True
            break
    return sections


def _chunk_section(
    section: _Section,
    page_number: int,
    *,
    target_tokens: int,
    overlap_tokens: int,
    start_chunk_index: int,
) -> list[TextChunk]:
    """Pack one section's body into chunks prefixed with its heading context."""
    body_text = "\n".join(section.body_lines).strip()
    if not body_text:
        return []

    heading = section.heading or ""
    prefix = section.prefix.strip()

    def overhead(is_first_group: bool) -> int:
        parts: list[str] = []
        if is_first_group and prefix:
            parts.append(prefix)
        if heading:
            parts.append(heading)
        return estimate_tokens("\n\n".join(parts)) if parts else 0

    unit_budget = max(50, target_tokens - overhead(is_first_group=True))
    units = _split_into_units(body_text, unit_budget)
    if not units:
        return []

    # Group core units, remembering the overlap string that precedes each group.
    groups: list[list] = []  # each item: [overlap_text, core_units]
    current_overlap = ""
    current_units: list[str] = []
    for unit in units:
        if not current_units:
            current_units = [unit]
            continue
        is_first_group = not groups
        candidate_body = "\n\n".join(([current_overlap] if current_overlap else []) + [*current_units, unit])
        if estimate_tokens(candidate_body) + overhead(is_first_group) <= target_tokens:
            current_units.append(unit)
            continue
        groups.append([current_overlap, current_units])
        budget = max(0, target_tokens - estimate_tokens(unit) - overhead(is_first_group=False) - 1)
        current_overlap = _build_overlap_tail(
            "\n\n".join(current_units), overlap_tokens, budget
        )
        current_units = [unit]
    groups.append([current_overlap, current_units])

    def render(group: list, is_first: bool) -> str:
        parts: list[str] = []
        if is_first and prefix:
            parts.append(prefix)
        if heading:
            parts.append(heading)
        body_parts = ([group[0]] if group[0] else []) + list(group[1])
        parts.append("\n\n".join(body_parts))
        return "\n\n".join(parts)

    # Rebalance a tiny tail group: merge into its predecessor if it fits,
    # otherwise move trailing units forward until the tail is useful-sized.
    min_tail_tokens = max(25, int(target_tokens * 0.3))
    while len(groups) >= 2 and estimate_tokens(render(groups[-1], is_first=False)) < min_tail_tokens:
        prev_overlap, prev_units = groups[-2]
        last_overlap, last_units = groups[-1]
        merged_est = estimate_tokens(render([prev_overlap, [*prev_units, *last_units]], is_first=len(groups) == 2))
        if merged_est <= target_tokens:
            groups[-2:] = [[prev_overlap, [*prev_units, *last_units]]]
            continue
        if len(prev_units) <= 1:
            break
        moved_unit = prev_units[-1]
        remaining_prev_text = "\n\n".join(prev_units[:-1])
        budget = max(0, target_tokens - estimate_tokens(moved_unit) - overhead(is_first_group=False) - 1)
        new_overlap = _build_overlap_tail(remaining_prev_text, overlap_tokens, budget)
        if estimate_tokens(render([new_overlap, [moved_unit, *last_units]], is_first=False)) > target_tokens:
            break
        groups[-2][1] = prev_units[:-1]
        groups[-1] = [new_overlap, [moved_unit, *last_units]]

    chunks: list[TextChunk] = []
    next_index = start_chunk_index
    for group_index, group in enumerate(groups):
        text = render(group, is_first=group_index == 0)
        chunks.append(
            TextChunk(
                chunk_index=next_index,
                page_number=page_number,
                text=text,
                estimated_tokens=estimate_tokens(text),
                section=heading,
            )
        )
        next_index += 1
    return chunks


def chunk_page_text(
    page_text: str,
    page_number: int,
    *,
    target_tokens: int = 200,
    overlap_tokens: int = 30,
    start_chunk_index: int = 0,
) -> list[TextChunk]:
    """Chunk a single page's text section by section without mixing pages."""
    if target_tokens <= 0:
        raise ValueError("target_tokens must be positive")
    if overlap_tokens < 0 or overlap_tokens >= target_tokens:
        raise ValueError("overlap_tokens must be >= 0 and < target_tokens")

    cleaned = page_text.strip()
    if not cleaned:
        return []

    sections = _merge_tiny_sections(_split_sections(cleaned), target_tokens)
    chunks: list[TextChunk] = []
    next_index = start_chunk_index
    for section in sections:
        section_chunks = _chunk_section(
            section,
            page_number,
            target_tokens=target_tokens,
            overlap_tokens=overlap_tokens,
            start_chunk_index=next_index,
        )
        chunks.extend(section_chunks)
        next_index += len(section_chunks)
    return chunks


def chunk_document_pages(
    pages: Sequence[ExtractedPage],
    *,
    target_tokens: int = 200,
    overlap_tokens: int = 30,
    document_context: str = "",
) -> list[TextChunk]:
    """Chunk each extracted PDF page independently while preserving original page numbers.

    `document_context` (e.g. extracted document header or filename title) is
    prepended to the first chunk only, as light retrieval context; it never
    replaces extracted text.
    """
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

    context = document_context.strip()
    if context and all_chunks:
        first = all_chunks[0]
        contextual_text = f"{context}\n\n{first.text}"
        all_chunks[0] = replace(
            first, text=contextual_text, estimated_tokens=estimate_tokens(contextual_text)
        )

    return all_chunks
