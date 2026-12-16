"""Stable document identity based on file bytes and the processing pipeline.

A document is identified by:

* ``content_hash`` — SHA-256 of the original uploaded PDF bytes.
* ``pipeline_signature`` — a canonical digest of every processing setting and
  engine version that can change the extracted pages, chunks, or embeddings.

Conversation storage uses the pair to decide whether a re-uploaded file is the
same document version. Changing a relevant setting creates a new identity.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import pymupdf

from backend.app.core.config import Settings


# Bump these versions whenever the corresponding code path changes the output
# for the same input and settings (not for cosmetic refactors).
PIPELINE_VERSION = 1
EXTRACTION_NORMALIZER_VERSION = 1
CHUNKING_ALGORITHM_VERSION = 1


def compute_content_hash(raw_pdf_bytes: bytes) -> str:
    """Return the SHA-256 hex digest of the original PDF bytes."""
    if not isinstance(raw_pdf_bytes, (bytes, bytearray)):
        raise TypeError("raw_pdf_bytes must be bytes.")
    return hashlib.sha256(bytes(raw_pdf_bytes)).hexdigest()


def pipeline_components(
    settings: Settings,
    *,
    pymupdf_version: str | None = None,
) -> dict[str, Any]:
    """Return the canonical components that define document compatibility.

    Only settings that can change the extracted pages, chunk boundaries, or
    vectors for an accepted PDF are included.

    Intentionally excluded:
    - Retrieval/answer-generation settings (thresholds, top-k, summary budgets,
      LLM model, prompts, query instructions) and operational timeouts: they do
      not affect stored document content.
    - MAX_UPLOAD_BYTES / MAX_PDF_PAGES: admission limits only. They decide
      whether a file is accepted, but do not alter extraction/chunking/embedding
      output for a PDF that is already accepted.
    - EMBED_BATCH_SIZE: request batching only. The embedding client sends the
      same texts to the same model and preserves result order; batching changes
      request shape, not vector content.
    """
    engine_version = pymupdf_version or getattr(
        pymupdf, "__version__", "unknown"
    )
    return {
        "pipeline_version": PIPELINE_VERSION,
        "extraction": {
            "engine": "pymupdf",
            "engine_version": str(engine_version),
            "text_mode": "text",
            "normalizer_version": EXTRACTION_NORMALIZER_VERSION,
        },
        "chunking": {
            "algorithm_version": CHUNKING_ALGORITHM_VERSION,
            "target_tokens": int(settings.chunk_target_tokens),
            "overlap_tokens": int(settings.chunk_overlap_tokens),
        },
        "embeddings": {
            "model": settings.embedding_model,
        },
    }


def build_pipeline_signature(
    settings: Settings,
    *,
    pymupdf_version: str | None = None,
) -> str:
    """Build a stable signature from canonical JSON of the pipeline settings."""
    canonical = json.dumps(
        pipeline_components(settings, pymupdf_version=pymupdf_version),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"v{PIPELINE_VERSION}:{digest}"


def compute_document_id(content_hash: str, pipeline_signature: str) -> str:
    """Derive a stable document id from the identity pair.

    The id is the full SHA-256 hex digest of ``content_hash`` and
    ``pipeline_signature``. It is deterministic, so re-uploading the same bytes
    with the same pipeline preserves the public id even if the local registry is
    recreated. The full digest avoids unnecessary truncation-collision risk.
    """
    if not content_hash or not pipeline_signature:
        raise ValueError("content_hash and pipeline_signature must not be empty.")
    seed = f"{content_hash}\n{pipeline_signature}".encode("utf-8")
    return hashlib.sha256(seed).hexdigest()
