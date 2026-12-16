"""FastAPI application entry point for Local PDF Assistant."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.api.chat import router as chat_router
from backend.app.api.conversations import router as conversations_router
from backend.app.api.documents import router as documents_router
from backend.app.api.health import router as health_router
from backend.app.api.retrieval import router as retrieval_router
from backend.app.core.config import Settings, get_settings
from backend.app.services.chat_history import ChatHistoryStore
from backend.app.services.document_store import DocumentStore


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = settings or get_settings()

    application = FastAPI(
        title="Local PDF Assistant API",
        version="0.1.0",
    )
    application.state.document_store = DocumentStore()
    application.state.chat_history = ChatHistoryStore(settings.chat_db_path)

    @application.on_event("startup")
    async def _startup_chat_history() -> None:
        """Initialize history storage and recover interrupted pending turns."""
        store: ChatHistoryStore = application.state.chat_history
        store.initialize()
        store.mark_pending_interrupted()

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
    application.include_router(conversations_router)
    application.include_router(retrieval_router)
    application.include_router(chat_router)

    # Serve the pre-built frontend from this same origin (port 8000) so the
    # browser experiences no CORS friction in the primary local run mode.
    # Mounted after the API routers; GET / keeps returning its JSON payload.
    frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
    if frontend_dir.is_dir():
        application.mount(
            "/app",
            StaticFiles(directory=str(frontend_dir), html=True),
            name="frontend",
        )

    return application


app = create_app()
