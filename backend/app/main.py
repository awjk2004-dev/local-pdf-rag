"""FastAPI application entry point for Local PDF Assistant."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.chat import router as chat_router
from backend.app.api.documents import router as documents_router
from backend.app.api.health import router as health_router
from backend.app.api.retrieval import router as retrieval_router
from backend.app.core.config import get_settings
from backend.app.services.document_store import DocumentStore


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title="Local PDF Assistant API",
        version="0.1.0",
    )
    application.state.document_store = DocumentStore()

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @application.get("/")
    async def root() -> dict[str, str]:
        """Return simple application identification metadata."""
        return {
            "application": "Local PDF Assistant",
            "status": "running",
        }

    application.include_router(health_router)
    application.include_router(documents_router)
    application.include_router(retrieval_router)
    application.include_router(chat_router)
    return application


app = create_app()
