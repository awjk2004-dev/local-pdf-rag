"""Tests for Stage 6: frontend served by the backend from the same origin."""

import unittest

from fastapi.testclient import TestClient

from backend.app.main import create_app


class TestFrontendServing(unittest.TestCase):
    """The pre-built frontend is served under /app without breaking GET /."""

    def setUp(self) -> None:
        self.client = TestClient(create_app())

    def test_frontend_index_served_at_app_and_root_stays_json(self) -> None:
        res = self.client.get("/app/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("text/html", res.headers.get("content-type", ""))
        self.assertIn("Local PDF Assistant", res.text)
        self.assertIn("js/app.js", res.text)

        root_res = self.client.get("/")
        self.assertEqual(root_res.status_code, 200)
        self.assertEqual(
            root_res.json(),
            {"application": "Local PDF Assistant", "status": "running"},
        )

    def test_frontend_js_uses_real_endpoints_without_mock_data(self) -> None:
        res = self.client.get("/app/js/app.js")
        self.assertEqual(res.status_code, 200)
        js = res.text
        self.assertIn("/api/chat/ask", js)
        self.assertIn("/api/documents/upload", js)
        self.assertIn("/api/documents/current", js)
        self.assertIn("/api/health", js)
        # Runtime mock-data paths from the pre-integration UI are gone.
        self.assertNotIn("SAMPLE_QA", js)
        self.assertNotIn("buildDemoResponse", js)
        self.assertNotIn("loadSampleDocument", js)
        self.assertNotIn("Demo Response", js)

    def test_cors_allows_local_static_dev_origin_only(self) -> None:
        allowed = self.client.get(
            "/",
            headers={"Origin": "http://127.0.0.1:5500"},
        )
        self.assertEqual(
            allowed.headers.get("access-control-allow-origin"),
            "http://127.0.0.1:5500",
        )

        disallowed = self.client.get(
            "/",
            headers={"Origin": "http://example.com"},
        )
        self.assertIsNone(disallowed.headers.get("access-control-allow-origin"))


if __name__ == "__main__":
    unittest.main()
