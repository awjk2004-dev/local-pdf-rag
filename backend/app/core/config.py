"""Environment-driven settings for Local PDF Assistant."""

from dataclasses import dataclass, field
import os
from pathlib import Path


DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_LLM_MODEL = "granite3.3:2b"
DEFAULT_EMBEDDING_MODEL = "qwen3-embedding:0.6b"
DEFAULT_OLLAMA_TIMEOUT_SECONDS = 5.0
DEFAULT_OLLAMA_EMBED_TIMEOUT_SECONDS = 60.0

# Chat history is persisted locally in SQLite. The database stores document
# metadata, conversations, messages, and citation snapshots — never PDF bytes,
# chunks, or embedding vectors.
DEFAULT_CHAT_DB_PATH = str(
    Path(__file__).resolve().parents[3] / "data" / "chat_history.sqlite3"
)

# Conservative safeguards sized for an 8GB RAM local laptop running Ollama alongside FastAPI:
# - 10 MB max upload keeps raw PDF bytes + PyMuPDF decoding buffers modest in RAM.
# - 100 max pages bounds in-memory extracted text (and future embedding workload).
DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
DEFAULT_MAX_PDF_PAGES = 100

# Chunking targets (using approximate bilingual token estimation, not an exact BPE tokenizer).
# Section-aware packing at ~200 tokens keeps short facts (names, contacts) from
# being diluted inside large heterogeneous chunks.
DEFAULT_CHUNK_TARGET_TOKENS = 200
DEFAULT_CHUNK_OVERLAP_TOKENS = 30
DEFAULT_EMBED_BATCH_SIZE = 16

# Qwen3-Embedding query instruction, applied ONLY to Arabic queries (measured
# to raise Arabic cosine scores without affecting English queries, which are
# embedded bare). Set ARABIC_QUERY_INSTRUCTION="" to disable.
DEFAULT_ARABIC_QUERY_INSTRUCTION = (
    "Instruct: بالنظر إلى استعلام المستخدم، استرجع المقاطع ذات الصلة "
    "التي تجيب عن الاستعلام\nQuery:"
)

# Summary-question coverage: cap the diverse excerpt set sent to the LLM.
# Sized to fit comfortably in Ollama's default context window on CPU.
DEFAULT_SUMMARY_MAX_CHUNKS = 6
DEFAULT_SUMMARY_MAX_CHARS = 4500

# Retrieval defaults
DEFAULT_RETRIEVAL_TOP_K = 5
DEFAULT_MAX_RETRIEVAL_TOP_K = 20

# Grounded generation defaults (conservative for 8GB RAM / Intel i5-7200U CPU).
# Note: 0.35 is an initial conservative cosine-similarity floor; it must be evaluated
# and tuned against real domain PDFs.
DEFAULT_MIN_SIMILARITY_THRESHOLD = 0.35
# Multi-chunk grounded generations measure ~90-100s on the target CPU class,
# so the previous 90s ceiling intermittently timed out legitimate answers.
DEFAULT_OLLAMA_CHAT_TIMEOUT_SECONDS = 180.0
DEFAULT_LLM_TEMPERATURE = 0.1
DEFAULT_LLM_MAX_TOKENS = 512


def _read_float_in_range(env_name: str, default: float, min_val: float, max_val: float) -> float:
    """Parse a float environment override within [min_val, max_val], else default."""
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
        return value if min_val <= value <= max_val else default
    except ValueError:
        return default


def _read_positive_int(env_name: str, default: int) -> int:
    """Parse a positive integer environment override, falling back to default."""
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
        return value if value > 0 else default
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Runtime configuration loaded from environment variables."""

    ollama_base_url: str = DEFAULT_OLLAMA_BASE_URL
    llm_model: str = DEFAULT_LLM_MODEL
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    ollama_timeout_seconds: float = DEFAULT_OLLAMA_TIMEOUT_SECONDS
    ollama_embed_timeout_seconds: float = DEFAULT_OLLAMA_EMBED_TIMEOUT_SECONDS
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES
    max_pdf_pages: int = DEFAULT_MAX_PDF_PAGES
    chunk_target_tokens: int = DEFAULT_CHUNK_TARGET_TOKENS
    chunk_overlap_tokens: int = DEFAULT_CHUNK_OVERLAP_TOKENS
    embed_batch_size: int = DEFAULT_EMBED_BATCH_SIZE
    arabic_query_instruction: str = DEFAULT_ARABIC_QUERY_INSTRUCTION
    summary_max_chunks: int = DEFAULT_SUMMARY_MAX_CHUNKS
    summary_max_chars: int = DEFAULT_SUMMARY_MAX_CHARS
    default_retrieval_top_k: int = DEFAULT_RETRIEVAL_TOP_K
    max_retrieval_top_k: int = DEFAULT_MAX_RETRIEVAL_TOP_K
    min_similarity_threshold: float = DEFAULT_MIN_SIMILARITY_THRESHOLD
    ollama_chat_timeout_seconds: float = DEFAULT_OLLAMA_CHAT_TIMEOUT_SECONDS
    llm_temperature: float = DEFAULT_LLM_TEMPERATURE
    llm_max_tokens: int = DEFAULT_LLM_MAX_TOKENS
    chat_db_path: str = DEFAULT_CHAT_DB_PATH
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: (
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            # Optional static dev server for the frontend (e.g. python -m http.server 5500).
            # Primary run mode serves the frontend from this backend on port 8000 (see main.py).
            "http://localhost:5500",
            "http://127.0.0.1:5500",
        )
    )


def get_settings() -> Settings:
    """Read current environment variables with .env.example defaults."""
    raw_url = os.getenv("OLLAMA_BASE_URL", DEFAULT_OLLAMA_BASE_URL).strip()
    ollama_base_url = (raw_url or DEFAULT_OLLAMA_BASE_URL).rstrip("/")

    llm_model = os.getenv("LLM_MODEL", DEFAULT_LLM_MODEL).strip() or DEFAULT_LLM_MODEL
    embedding_model = (
        os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip()
        or DEFAULT_EMBEDDING_MODEL
    )
    chat_db_path = (
        os.getenv("CHAT_DB_PATH", DEFAULT_CHAT_DB_PATH).strip()
        or DEFAULT_CHAT_DB_PATH
    )

    return Settings(
        ollama_base_url=ollama_base_url,
        llm_model=llm_model,
        embedding_model=embedding_model,
        chat_db_path=chat_db_path,
        ollama_embed_timeout_seconds=float(
            _read_positive_int(
                "OLLAMA_EMBED_TIMEOUT_SECONDS",
                int(DEFAULT_OLLAMA_EMBED_TIMEOUT_SECONDS),
            )
        ),
        ollama_chat_timeout_seconds=float(
            _read_positive_int(
                "OLLAMA_CHAT_TIMEOUT_SECONDS",
                int(DEFAULT_OLLAMA_CHAT_TIMEOUT_SECONDS),
            )
        ),
        min_similarity_threshold=_read_float_in_range(
            "MIN_SIMILARITY_THRESHOLD",
            DEFAULT_MIN_SIMILARITY_THRESHOLD,
            0.0,
            1.0,
        ),
        max_upload_bytes=_read_positive_int("MAX_UPLOAD_BYTES", DEFAULT_MAX_UPLOAD_BYTES),
        max_pdf_pages=_read_positive_int("MAX_PDF_PAGES", DEFAULT_MAX_PDF_PAGES),
        arabic_query_instruction=os.getenv(
            "ARABIC_QUERY_INSTRUCTION", DEFAULT_ARABIC_QUERY_INSTRUCTION
        ).strip(),
        summary_max_chunks=_read_positive_int(
            "SUMMARY_MAX_CHUNKS", DEFAULT_SUMMARY_MAX_CHUNKS
        ),
        summary_max_chars=_read_positive_int(
            "SUMMARY_MAX_CHARS", DEFAULT_SUMMARY_MAX_CHARS
        ),
    )
