"""Asynchronous Ollama health and model availability check."""

from typing import Any
import httpx

from backend.app.core.config import Settings


def _extract_model_names(payload: Any) -> set[str]:
    """Extract normalized model identifiers from Ollama /api/tags JSON."""
    if not isinstance(payload, dict):
        return set()

    raw_models = payload.get("models")
    if not isinstance(raw_models, list):
        return set()

    names: set[str] = set()
    for item in raw_models:
        if not isinstance(item, dict):
            continue
        for key in ("name", "model"):
            val = item.get(key)
            if isinstance(val, str) and val.strip():
                names.add(val.strip())
    return names


def _is_model_available(required: str, available_names: set[str]) -> bool:
    """Return True if the required model (with or without explicit tag) exists."""
    if required in available_names:
        return True
    if ":" not in required and f"{required}:latest" in available_names:
        return True
    return False


def _build_health_payload(
    settings: Settings,
    *,
    ollama_connected: bool,
    llm_available: bool,
    embedding_available: bool,
    active_document: dict[str, Any] | None,
    detail: str | None,
) -> dict[str, Any]:
    """Construct the standardized /api/health response dictionary."""
    is_ok = ollama_connected and llm_available and embedding_available
    return {
        "status": "ok" if is_ok else "degraded",
        "ollama_connected": ollama_connected,
        "models": {
            "llm": settings.llm_model,
            "llm_available": llm_available,
            "embedding": settings.embedding_model,
            "embedding_available": embedding_available,
        },
        "active_document": active_document,
        "detail": None if is_ok else detail,
    }


async def check_ollama_health(
    settings: Settings,
    client: httpx.AsyncClient | None = None,
    active_document: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Query Ollama /api/tags asynchronously without raising on connection errors."""
    tags_url = f"{settings.ollama_base_url}/api/tags"

    try:
        if client is not None:
            response = await client.get(tags_url, timeout=settings.ollama_timeout_seconds)
        else:
            async with httpx.AsyncClient(timeout=settings.ollama_timeout_seconds) as async_client:
                response = await async_client.get(tags_url)

        response.raise_for_status()
        payload = response.json()
    except httpx.TimeoutException:
        return _build_health_payload(
            settings,
            ollama_connected=False,
            llm_available=False,
            embedding_available=False,
            active_document=active_document,
            detail=f"Timed out connecting to Ollama at {settings.ollama_base_url}.",
        )
    except httpx.HTTPStatusError as exc:
        return _build_health_payload(
            settings,
            ollama_connected=False,
            llm_available=False,
            embedding_available=False,
            active_document=active_document,
            detail=f"Ollama returned HTTP {exc.response.status_code} from /api/tags.",
        )
    except httpx.RequestError as exc:
        return _build_health_payload(
            settings,
            ollama_connected=False,
            llm_available=False,
            embedding_available=False,
            active_document=active_document,
            detail=f"Unable to reach Ollama at {settings.ollama_base_url}: {exc}",
        )
    except ValueError:
        return _build_health_payload(
            settings,
            ollama_connected=False,
            llm_available=False,
            embedding_available=False,
            active_document=active_document,
            detail="Received invalid JSON from Ollama /api/tags.",
        )

    available_names = _extract_model_names(payload)
    llm_available = _is_model_available(settings.llm_model, available_names)
    embedding_available = _is_model_available(settings.embedding_model, available_names)

    missing_models: list[str] = []
    if not llm_available:
        missing_models.append(settings.llm_model)
    if not embedding_available:
        missing_models.append(settings.embedding_model)

    detail = (
        f"Missing required Ollama model(s): {', '.join(missing_models)}."
        if missing_models
        else None
    )

    return _build_health_payload(
        settings,
        ollama_connected=True,
        llm_available=llm_available,
        embedding_available=embedding_available,
        active_document=active_document,
        detail=detail,
    )
