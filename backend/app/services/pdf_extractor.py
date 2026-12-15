"""In-memory PDF validation and page-aware text extraction using PyMuPDF."""

from pathlib import PurePosixPath, PureWindowsPath
import re
import uuid

import pymupdf

from backend.app.services.document_store import ExtractedPage, StoredDocument


class PdfValidationError(Exception):
    """Structured validation error raised during PDF inspection or extraction."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


_HEADING_GROUP_SPLIT_RE = re.compile(r"\s{2,}")


def _collapse_letter_spaced_line(line: str) -> str:
    """Collapse a letter-spaced heading line, e.g. 'C O N TA C T' -> 'CONTACT'.

    Some PDFs render headings with tracking (extra space between letters), and
    PyMuPDF preserves those spaces in extracted text. Only lines made almost
    entirely of 1-2 character uppercase tokens are collapsed, grouped by the
    wider gaps that separate words ('T E C H N I C A L   S K I L L S' ->
    'TECHNICAL SKILLS'). Ordinary prose lines are returned unchanged.
    """
    stripped = line.strip()
    if not stripped:
        return line
    tokens = stripped.split()
    if len(tokens) < 3:
        return line
    if not all(tok.isalpha() and tok.isupper() and len(tok) <= 2 for tok in tokens):
        return line
    single_char = sum(1 for tok in tokens if len(tok) == 1)
    if single_char < len(tokens) * 0.6 or sum(len(tok) for tok in tokens) < 4:
        return line
    groups = [group.replace(" ", "") for group in _HEADING_GROUP_SPLIT_RE.split(stripped)]
    collapsed = " ".join(group for group in groups if group)
    return collapsed if len(collapsed.replace(" ", "")) >= 4 else line


def _normalize_page_text(text: str) -> str:
    """Collapse letter-spaced heading lines while preserving line structure."""
    return "\n".join(_collapse_letter_spaced_line(line) for line in text.split("\n"))


def sanitize_filename(raw_filename: str | None) -> str:
    """Extract a safe display filename without trusting it as a filesystem path."""
    if not raw_filename:
        return ""
    base = PureWindowsPath(PurePosixPath(raw_filename).name).name
    cleaned = "".join(ch for ch in base if ch.isprintable() and ch not in "/\\\x00").strip()
    if cleaned in ("", ".", ".."):
        return ""
    return cleaned


def validate_filename_extension(raw_filename: str | None) -> str:
    """Ensure the uploaded filename ends with .pdf and return sanitized name."""
    filename = sanitize_filename(raw_filename)
    if not filename or not filename.lower().endswith(".pdf"):
        raise PdfValidationError(
            status_code=400,
            error_code="INVALID_FILE_TYPE",
            message="Only PDF files (.pdf) are supported.",
        )
    return filename


def extract_pdf_document(
    *,
    filename: str,
    raw_bytes: bytes,
    max_upload_bytes: int,
    max_pdf_pages: int,
) -> StoredDocument:
    """Validate raw PDF bytes in memory and extract text page by page."""
    size_bytes = len(raw_bytes)
    if size_bytes == 0:
        raise PdfValidationError(
            status_code=400,
            error_code="EMPTY_FILE",
            message="The uploaded PDF file is empty.",
        )

    if size_bytes > max_upload_bytes:
        max_mb = max_upload_bytes // (1024 * 1024)
        raise PdfValidationError(
            status_code=413,
            error_code="FILE_TOO_LARGE",
            message=f"PDF file exceeds the maximum allowed size of {max_mb} MB.",
        )

    if b"%PDF-" not in raw_bytes[:1024]:
        raise PdfValidationError(
            status_code=400,
            error_code="INVALID_PDF_CONTENT",
            message="The uploaded file does not contain a valid PDF header.",
        )

    try:
        pdf_doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        raise PdfValidationError(
            status_code=400,
            error_code="CORRUPTED_PDF",
            message="The uploaded PDF is corrupted or unreadable.",
        ) from exc

    try:
        if pdf_doc.needs_pass or pdf_doc.is_encrypted:
            raise PdfValidationError(
                status_code=400,
                error_code="ENCRYPTED_PDF",
                message="Encrypted or password-protected PDFs are not supported.",
            )

        page_count = pdf_doc.page_count
        if page_count <= 0:
            raise PdfValidationError(
                status_code=400,
                error_code="CORRUPTED_PDF",
                message="The uploaded PDF contains no valid pages.",
            )

        if page_count > max_pdf_pages:
            raise PdfValidationError(
                status_code=400,
                error_code="PAGE_LIMIT_EXCEEDED",
                message=f"PDF has {page_count} pages, exceeding the limit of {max_pdf_pages} pages.",
            )

        extracted_pages: list[ExtractedPage] = []
        for page_index in range(page_count):
            try:
                page = pdf_doc.load_page(page_index)
                text = _normalize_page_text(page.get_text("text").strip())
            except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
                raise PdfValidationError(
                    status_code=400,
                    error_code="CORRUPTED_PDF",
                    message=f"Failed to read page {page_index + 1} of the PDF.",
                ) from exc

            if text:
                extracted_pages.append(
                    ExtractedPage(page_number=page_index + 1, text=text)
                )
    finally:
        pdf_doc.close()

    if not extracted_pages:
        raise PdfValidationError(
            status_code=400,
            error_code="NO_EXTRACTABLE_TEXT",
            message="The uploaded PDF contains no extractable text.",
        )

    return StoredDocument(
        document_id=uuid.uuid4().hex[:12],
        filename=filename,
        size_bytes=size_bytes,
        page_count=page_count,
        pages=tuple(extracted_pages),
    )
