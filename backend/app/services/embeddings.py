"""Local Ollama embedding generation client (/api/embed)."""

from typing import Any, Sequence
import httpx

from backend.app.core.config import Settings


class EmbeddingServiceError(Exception):
    """Structured error raised when local Ollama embedding generation fails."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


def _parse_embeddings_payload(payload: Any, expected_count: int) -> list[tuple[float, ...]]:
    """Validate and normalize vectors returned by Ollama /api/embed."""
    if not isinstance(payload, dict):
        raise EmbeddingServiceError(
            status_code=502,
            error_code="INVALID_EMBEDDING_RESPONSE",
            message="Received non-object JSON payload from Ollama /api/embed.",
        )

    raw_vectors = payload.get("embeddings")
    if not isinstance(raw_vectors, list) or len(raw_vectors) != expected_count:
        raise EmbeddingServiceError(
            status_code=502,
            error_code="INVALID_EMBEDDING_RESPONSE",
            message="Ollama /api/embed returned an unexpected number of embedding vectors.",
        )

    vectors: list[tuple[float, ...]] = []
    expected_dim: int | None = None

    for item in raw_vectors:
        if not isinstance(item, list) or not item:
            raise EmbeddingServiceError(
                status_code=502,
                error_code="INVALID_EMBEDDING_RESPONSE",
                message="Ollama /api/embed returned an empty or malformed vector.",
            )
        try:
            vector = tuple(float(v) for v in item)
        except (TypeError, ValueError) as exc:
            raise EmbeddingServiceError(
                status_code=502,
                error_code="INVALID_EMBEDDING_RESPONSE",
                message="Ollama /api/embed returned non-numeric vector values.",
            ) from exc

        if expected_dim is None:
            expected_dim = len(vector)
        elif len(vector) != expected_dim:
            raise EmbeddingServiceError(
                status_code=502,
                error_code="INVALID_EMBEDDING_RESPONSE",
                message="Ollama /api/embed returned inconsistent vector dimensions.",
            )

        vectors.append(vector)

    return vectors


async def _request_embed_batch(
    client: httpx.AsyncClient,
    embed_url: str,
    model: str,
    batch: Sequence[str],
    timeout_seconds: float,
) -> list[tuple[float, ...]]:
    """Send one embedding batch request to Ollama /api/embed."""
    try:
        response = await client.post(
            embed_url,
            json={"model": model, "input": list(batch)},
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
    except httpx.TimeoutException as exc:
        raise EmbeddingServiceError(
            status_code=504,
            error_code="EMBEDDING_TIMEOUT",
            message="Timed out waiting for Ollama to generate embeddings.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise EmbeddingServiceError(
            status_code=503 if status >= 500 or status == 404 else 502,
            error_code="OLLAMA_EMBED_ERROR",
            message=f"Ollama embedding request failed with HTTP {status}.",
        ) from exc
    except httpx.RequestError as exc:
        raise EmbeddingServiceError(
            status_code=503,
            error_code="OLLAMA_UNREACHABLE",
            message=f"Unable to reach local Ollama embedding service: {exc}",
        ) from exc
    except ValueError as exc:
        raise EmbeddingServiceError(
            status_code=502,
            error_code="INVALID_EMBEDDING_RESPONSE",
            message="Received invalid JSON from Ollama /api/embed.",
        ) from exc

    return _parse_embeddings_payload(payload, expected_count=len(batch))


async def generate_embeddings(
    texts: Sequence[str],
    settings: Settings,
    client: httpx.AsyncClient | None = None,
) -> list[tuple[float, ...]]:
    """Generate an embedding vector for every text chunk using local Ollama."""
    if not texts:
        return []

    embed_url = f"{settings.ollama_base_url}/api/embed"
    batch_size = max(1, settings.embed_batch_size)
    all_vectors: list[tuple[float, ...]] = []

    if client is not None:
        for idx in range(0, len(texts), batch_size):
            batch = texts[idx : idx + batch_size]
            vectors = await _request_embed_batch(
                client,
                embed_url,
                settings.embedding_model,
                batch,
                settings.ollama_embed_timeout_seconds,
            )
            all_vectors.extend(vectors)
        return all_vectors

    async with httpx.AsyncClient(timeout=settings.ollama_embed_timeout_seconds) as async_client:
        for idx in range(0, len(texts), batch_size):
            batch = texts[idx : idx + batch_size]
            vectors = await _request_embed_batch(
                async_client,
                embed_url,
                settings.embedding_model,
                batch,
                settings.ollama_embed_timeout_seconds,
            )
            all_vectors.extend(vectors)

    return all_vectors
