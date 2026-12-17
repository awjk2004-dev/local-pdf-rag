# Local PDF Assistant

A **local-first** question-answering app for PDF documents. Upload a PDF, ask
questions about it in English or Arabic, and get answers generated **only**
from the document's own passages — each answer carrying page-level citations
you can inspect. Everything runs on your own machine: no cloud APIs, no
external services, no API keys.

![Stack](https://img.shields.io/badge/Python-3.12-184e35) ![Backend](https://img.shields.io/badge/FastAPI-local-184e35) ![Models](https://img.shields.io/badge/Ollama-granite3.3%3A2b-184e35)

## Features

- **In-memory PDF ingestion** — text extraction (PyMuPDF), page-aware
  chunking with bilingual (Arabic/English) token estimation and overlap.
- **Local embeddings & retrieval** — chunks are embedded with
  `qwen3-embedding:0.6b` via Ollama and ranked by cosine similarity.
- **Grounded answers** — `granite3.3:2b` answers strictly from retrieved
  chunks above a similarity threshold; when the document has no relevant
  passage, the app says so (`insufficient_information`) instead of inventing.
- **Verifiable sources** — every answered response lists chunk index, page
  number, and the exact excerpt behind it.
- **Bilingual UI** — full English (LTR) / Arabic (RTL) interface with a
  language toggle; answers follow the language of your question.
- **Live status** — the sidebar and top bar reflect real backend/Ollama
  health (connected / degraded / unreachable) and the active models.
- **Persistent chat history (SQLite)** — conversations, messages, and
  citation snapshots are stored locally in SQLite, so past chats survive
  restarts. Re-uploading the same PDF (recognized by content hash +
  processing pipeline) makes its old conversations resumable; opening a
  conversation for a different document is read-only. Only metadata,
  messages, and citations are stored — never PDF bytes, chunks, or vectors.
- **Hardened uploads** — size and page limits, encrypted/corrupt PDF
  rejection, and filename sanitization before anything is processed.

## Architecture

```
┌──────────────────────────── Browser ────────────────────────────┐
│  frontend/  (HTML + CSS + Vanilla JS, no build step)            │
│  served by the backend itself at  /app/   (same origin)         │
└──────────────┬──────────────────────────────────────────────────┘
               │  fetch: /api/documents/upload · /api/chat/ask · /api/health
┌──────────────▼─────────────── FastAPI (backend/) ───────────────┐
│  api/        documents · chat · retrieval · health              │
│  services/   pdf_extractor → chunker → embeddings (Ollama)      │
│              document_store (single active doc, in memory)      │
│              chat_store (SQLite: conversations + citations)     │
│              retrieval (cosine + threshold)                     │
│              answer_generator (grounded prompt → Ollama chat)   │
└──────────────┬──────────────────────────────────────────────────┘
               │  HTTPX (async)
┌──────────────▼─────────────── Ollama (localhost:11434) ─────────┐
│  granite3.3:2b (generation)   qwen3-embedding:0.6b (embeddings) │
└─────────────────────────────────────────────────────────────────┘
```

Request flow:

1. You upload a PDF → it is validated and text-extracted **in memory**
   (never written to disk), chunked per page, embedded, and stored as the
   single active document.
2. You ask a question → the question is embedded, chunks are ranked by
   cosine similarity, and only chunks scoring ≥ `MIN_SIMILARITY_THRESHOLD`
   are kept. (Summary questions instead use best-per-section coverage
   within a size budget, so the whole document can be represented.)
3. If nothing passes the threshold, the API returns
   `insufficient_information` without calling the LLM.
4. Otherwise the kept chunks (treated as untrusted data, delimiters escaped)
   are inserted into a strict grounded prompt for `granite3.3:2b`. If the
   model still cannot answer from them, its sentinel reply is converted to
   the same `insufficient_information` response.
5. Answered responses return the answer plus citations
   (`chunk_index`, `page_number`, `excerpt`, `similarity_score`).

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 (3.10+ works) |
| Backend | FastAPI, Uvicorn, HTTPX (async), PyMuPDF |
| Frontend | HTML, CSS, vanilla JavaScript — no framework, no build step |
| LLM (generation) | `granite3.3:2b` via Ollama |
| Embeddings | `qwen3-embedding:0.6b` via Ollama |
| Storage | Active document/chunks/vectors in memory; chat history in local SQLite (stdlib `sqlite3`, no extra dependency) |

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # App factory, CORS, serves frontend/ at /app/
│   │   ├── api/               # HTTP routers: health, documents, retrieval, chat
│   │   ├── core/config.py     # Environment-driven settings
│   │   └── services/          # PDF extraction, chunking, embeddings,
│   │                            # retrieval, grounded answer generation
│   └── requirements.txt
├── frontend/                  # index.html · css/style.css · js/app.js
├── tests/                     # unittest suites (mocked + opt-in live E2E)
├── data/                      # placeholder (documents are NOT stored here)
├── models/                    # placeholder (weights live in Ollama, not here)
├── .env.example               # documented configuration defaults
└── README.md
```

## Requirements

- Python 3.10+ (developed and tested on 3.12)
- [Ollama](https://ollama.com) running locally, with both models pulled:

  ```bash
  ollama pull granite3.3:2b
  ollama pull qwen3-embedding:0.6b
  ```

- Roughly 8 GB RAM is comfortable (both models together are ≈2.2 GB on disk;
  generation on CPU takes seconds to tens of seconds depending on the machine).

## Installation (from scratch)

```bash
git clone https://github.com/awjk2004-dev/local-pdf-rag.git
cd local-pdf-rag

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt

cp .env.example .env             # optional — defaults work without it
```

## Running

Start Ollama (skip if it already runs as a service/daemon), then start the
backend — it serves the API **and** the frontend on the same origin:

```bash
# terminal 1 (only if Ollama is not already running)
ollama serve

# terminal 2
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000/app/** in your browser.

> Alternative: serve `frontend/` with any static file server on port 5500
> (e.g. `python3 -m http.server 5500 --directory frontend`); the UI then
> calls the backend on port 8000 directly (CORS allows the local dev ports).
> Opening the page via `file://` is not supported.

## Usage

1. Drop a PDF onto the welcome panel (or use **Select PDF**).
   Uploads are capped at 10 MB and 100 pages by default; indexing happens
   locally and the document appears in the sidebar when ready.
2. Ask a question in English or Arabic in the composer at the bottom
   (or tap the suggested prompt). Answers appear with a sources section —
   expand any source to read the exact excerpt and page.
3. If the document does not contain the answer, you will see an
   *Insufficient information* response with no sources — by design.
4. **Remove document** (× in the sidebar list) deletes the active document
   from the backend; saved conversations stay in SQLite. **New Conversation**
   starts a fresh chat; past conversations live in the sidebar and can be
   reopened, continued (when the same PDF is active), or deleted.
5. Uploading a new PDF replaces the previous document everywhere
   (backend keeps exactly one active document).

## Configuration

All settings are environment-driven (see `.env.example`). Invalid numeric
values fall back to the defaults rather than crashing.

| Variable | Default | Meaning |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama endpoint |
| `LLM_MODEL` | `granite3.3:2b` | Generation model |
| `EMBEDDING_MODEL` | `qwen3-embedding:0.6b` | Embedding model |
| `MIN_SIMILARITY_THRESHOLD` | `0.35` | Minimum cosine score for a chunk to ground an answer |
| `OLLAMA_CHAT_TIMEOUT_SECONDS` | `180` | Per-request chat timeout |
| `OLLAMA_EMBED_TIMEOUT_SECONDS` | `60` | Per-batch embedding timeout |
| `ARABIC_QUERY_INSTRUCTION` | Arabic Qwen3 instruction prefix | Applied only to Arabic query embeddings; empty disables it |
| `SUMMARY_MAX_CHUNKS` | `6` | Max excerpts used for summary-coverage answers |
| `SUMMARY_MAX_CHARS` | `4500` | Max excerpt characters used for summary-coverage answers |
| `MAX_UPLOAD_BYTES` | `10485760` (10 MB) | Upload size cap |
| `MAX_PDF_PAGES` | `100` | Page-count cap |

Tune `MIN_SIMILARITY_THRESHOLD` against your own documents: too low admits
irrelevant chunks (and over-citation), too high rejects valid evidence.

## API reference

| Endpoint | Description |
|---|---|
| `GET /` | Service identification JSON |
| `GET /api/health` | Backend + Ollama connectivity, model availability, active-document metadata |
| `POST /api/documents/upload` | `multipart/form-data` with a PDF under field `file`; returns document metadata and extracted pages. Replaces the active document. |
| `DELETE /api/documents/current` | Clears the active document, chunks, and vectors |
| `POST /api/retrieval/search` | `{question, document_id, top_k?}` → ranked chunks with similarity scores |
| `POST /api/chat/ask` | `{question, document_id, top_k?, language?, conversation_id?}` → `{answer, status, language, model, sources[], retrieval}` where `status` is `answered` or `insufficient_information`; with `conversation_id`, the turn is saved to that conversation (409 if it belongs to a different document) |
| `POST /api/conversations` | Create a conversation for the active document |
| `GET /api/conversations` | List conversations (newest first, paginated, filterable by document) |
| `GET /api/conversations/{id}` | Conversation detail with messages and saved sources |
| `DELETE /api/conversations/{id}` | Delete a conversation and its messages |

Errors return `{"detail": {"error_code": "...", "message": "..."}}`
with the matching HTTP status (400 validation, 404 no/stale document,
413 too large, 422 malformed stored vectors, 502/503/504 Ollama problems).

## Testing

The regular suite is hermetic — Ollama is mocked, no network or models
needed:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

A live end-to-end test (real upload → English/Arabic grounded answers →
insufficient-information → delete) is available on demand and skips itself
when Ollama or the models are unavailable:

```bash
LOCAL_PDF_RAG_LIVE_E2E=1 .venv/bin/python -m unittest tests.test_live_e2e -v
```

Expect the live run to take one to three minutes on CPU (first generation
call loads the model).

## Security & privacy notes

- Uploaded PDFs are processed **in memory only** — PDF bytes, chunks, and
  vectors are never written to disk. Chat history (document metadata,
  messages, citation snapshots) is stored in a local SQLite database file
  that stays on your machine and is git-ignored.
- Filenames are sanitized (basename only, control/path characters removed)
  and used purely as display labels, never as filesystem paths.
- Uploads are size-bounded while streaming, header-checked, rejected when
  encrypted/corrupt, and capped by page count before text extraction.
- Retrieved PDF text is treated as untrusted data in the prompt; document
  and question delimiter tags are escaped case-insensitively so embedded
  text cannot break out of its excerpt block.
- The frontend renders all server/user text via `textContent` (no HTML
  injection sinks), and CORS is restricted to local origins
  (ports 8000 and 5500) with credentials disabled.
- No secrets belong in this repository: `.env` is git-ignored and only
  `.env.example` (defaults, no credentials) is tracked.
- This is a **single-user, local** tool with no authentication. Bind the
  server to `127.0.0.1` (as in the instructions above) and do not expose
  port 8000 to a network you do not trust.

## Known limitations

- **One document at a time.** The backend holds a single active document
  in memory; uploading a new PDF replaces the previous one, and restarting
  the server clears the active document (saved conversations remain in
  SQLite and become resumable when the same PDF is re-uploaded).
- **Local single-user persistence.** Chat history is stored in SQLite on
  your machine only; there are no accounts or user sessions.
- **Text PDFs only.** Scanned/image PDFs without an embedded text layer
  are rejected (`NO_EXTRACTABLE_TEXT`); there is no OCR. Extraction
  follows the PDF's internal text order, which can occasionally differ
  from visual reading order.
- **Approximate chunk sizing.** Token counts use a bilingual heuristic
  estimate (≈4 chars/token Latin, ≈2.2 Arabic), not the embedding model's
  exact tokenizer — section-aware chunks target approximately 200 tokens.
- **Prompt-based grounding.** Anti-hallucination relies on the similarity
  threshold plus a strict prompt and an insufficient-information sentinel;
  there is no deterministic post-generation verification, so always check
  the cited excerpts. The default threshold (0.35) is a conservative
  starting point that should be tuned per corpus.
- **Over-citation is possible.** Sources list every chunk above the
  threshold, including ones the model may not have actually used.
- **Latency.** Everything runs on CPU through Ollama: the first answer
  after startup triggers model loading and can take tens of seconds;
  follow-ups are typically a few seconds.
- **Answer language follows the question.** The backend detects Arabic vs
  English from the question text; the UI language toggle changes the
  interface (and RTL/LTR) only.
- **No streaming.** Answers arrive complete after generation finishes.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Status card shows *Degraded / Server unreachable* | Start Ollama (`ollama serve`) and pull both models; check `curl http://localhost:11434/api/tags`. |
| Upload fails with an embeddings/Ollama error | Ollama is down or `qwen3-embedding:0.6b` is missing — see above. |
| `FILE_TOO_LARGE` / `PAGE_LIMIT_EXCEEDED` | Raise `MAX_UPLOAD_BYTES` / `MAX_PDF_PAGES` in `.env` (RAM permitting). |
| `ENCRYPTED_PDF` | Remove the password from the PDF and re-upload. |
| `NO_EXTRACTABLE_TEXT` | The PDF has no text layer (scanned images); run OCR externally first. |
| Page won't load at `file://…` | Use http://127.0.0.1:8000/app/ instead (see *Running*). |
| Port 8000 already in use | Stop the other process or run Uvicorn with `--port 8001` and update the three `8000` references (CORS origins in `config.py`, `API_BASE` detection in `frontend/js/app.js`, open the matching `/app/` URL). |

## License

MIT — see [LICENSE](LICENSE).

## ملخص بالعربية

تطبيق ويب محلي بالكامل للإجابة عن الأسئلة من ملفات PDF دون أي خدمات سحابية:
تُرفع الملفات إلى خادم FastAPI محلي، تُستخرج نصوصها وتُقسّم إلى مقاطع
وتُضمَّن بنموذج `qwen3-embedding:0.6b` عبر Ollama، ثم يولّد
`granite3.3:2b` إجابات مستندة فقط إلى المقاطع المسترجعة مع توثيق رقم
الصفحة والمقتطف لكل مصدر، ويحفظ سجل المحادثات محلياً في SQLite
(بيانات وصفية ورسائل ومصادر فقط، دون حفظ ملف PDF نفسه). عند غياب المعلومات الكافية يصرّح التطبيق بذلك
بدلاً من الاختلاق. الواجهة ثنائية اللغة (عربي RTL / إنجليزي LTR) وتُقدَّم
نفسها من الخادم على المسار `/app/`. التشغيل: ثبت الحزم من
`backend/requirements.txt` واسحب النموذجين عبر Ollama ثم شغّل
`uvicorn backend.app.main:app --port 8000` وافتح
`http://127.0.0.1:8000/app/`.
