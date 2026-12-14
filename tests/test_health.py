"""Unit and integration tests for Phase 1 FastAPI foundation and health check."""

import asyncio
import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.app.core.config import Settings, get_settings
from backend.app.main import app
from backend.app.services.ollama_health import check_ollama_health


class TestHealthAndAppFoundation(unittest.TestCase):
    """Tests for root endpoint, CORS, config, and /api/health behavior."""

    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_root_endpoint(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "application": "Local PDF Assistant",
                "status": "running",
            },
        )

    def test_cors_allows_configured_local_origins_only(self) -> None:
        allowed_res = self.client.get(
            "/",
            headers={"Origin": "http://localhost:8000"},
        )
        self.assertEqual(
            allowed_res.headers.get("access-control-allow-origin"),
            "http://localhost:8000",
        )

        allowed_ip_res = self.client.get(
            "/",
            headers={"Origin": "http://127.0.0.1:8000"},
        )
        self.assertEqual(
            allowed_ip_res.headers.get("access-control-allow-origin"),
            "http://127.0.0.1:8000",
        )

        disallowed_res = self.client.get(
            "/",
            headers={"Origin": "http://example.com"},
        )
        self.assertIsNone(disallowed_res.headers.get("access-control-allow-origin"))

    def test_config_reads_env_vars_with_defaults(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            default_settings = get_settings()
            self.assertEqual(default_settings.ollama_base_url, "http://localhost:11434")
            self.assertEqual(default_settings.llm_model, "granite3.3:2b")
            self.assertEqual(default_settings.embedding_model, "qwen3-embedding:0.6b")

        with patch.dict(
            os.environ,
            {
                "OLLAMA_BASE_URL": "http://127.0.0.1:11435/",
                "LLM_MODEL": "custom-llm:1b",
                "EMBEDDING_MODEL": "custom-embed:latest",
            },
            clear=True,
        ):
            custom = get_settings()
            self.assertEqual(custom.ollama_base_url, "http://127.0.0.1:11435")
            self.assertEqual(custom.llm_model, "custom-llm:1b")
            self.assertEqual(custom.embedding_model, "custom-embed:latest")

    def test_health_ok_when_both_models_available(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/api/tags")
            return httpx.Response(
                200,
                json={
                    "models": [
                        {"name": "granite3.3:2b", "model": "granite3.3:2b"},
                        {"name": "qwen3-embedding:0.6b", "model": "qwen3-embedding:0.6b"},
                    ]
                },
            )

        async def run_check() -> dict:
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_client:
                return await check_ollama_health(Settings(), client=mock_client)

        result = asyncio.run(run_check())
        self.assertEqual(
            result,
            {
                "status": "ok",
                "ollama_connected": True,
                "models": {
                    "llm": "granite3.3:2b",
                    "llm_available": True,
                    "embedding": "qwen3-embedding:0.6b",
                    "embedding_available": True,
                },
                "active_document": None,
                "detail": None,
            },
        )

    def test_health_degraded_when_model_missing(self) -> None:
        def handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"models": [{"name": "granite3.3:2b"}]},
            )

        async def run_check() -> dict:
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_client:
                return await check_ollama_health(Settings(), client=mock_client)

        result = asyncio.run(run_check())
        self.assertEqual(result["status"], "degraded")
        self.assertTrue(result["ollama_connected"])
        self.assertTrue(result["models"]["llm_available"])
        self.assertFalse(result["models"]["embedding_available"])
        self.assertIn("qwen3-embedding:0.6b", result["detail"])

    def test_health_degraded_when_ollama_unreachable(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("Connection refused", request=request)

        async def run_check() -> dict:
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_client:
                return await check_ollama_health(Settings(), client=mock_client)

        result = asyncio.run(run_check())
        self.assertEqual(result["status"], "degraded")
        self.assertFalse(result["ollama_connected"])
        self.assertFalse(result["models"]["llm_available"])
        self.assertFalse(result["models"]["embedding_available"])
        self.assertIsNotNone(result["detail"])


if __name__ == "__main__":
    unittest.main()
