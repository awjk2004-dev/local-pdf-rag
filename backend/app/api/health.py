"""Health check API endpoint."""

from fastapi import APIRouter, Request

from backend.app.core.config import get_settings
from backend.app.services.ollama_health import check_ollama_health


router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health_check(request: Request) -> dict:
    """Return FastAPI, Ollama connectivity, models, and active document metadata."""
    settings = get_settings()
    active_document = request.app.state.document_store.get_current_metadata()
    return await check_ollama_health(settings, active_document=active_document)
