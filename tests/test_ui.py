import os
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app


class UIEndpointTests(TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_ui_page_returns_html(self) -> None:
        response = self.client.get("/ui")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn("Goodreads Library", response.text)
        self.assertIn("/static/app.js", response.text)

    def test_static_assets_are_served(self) -> None:
        css = self.client.get("/static/styles.css")
        js = self.client.get("/static/app.js")

        self.assertEqual(css.status_code, 200)
        self.assertEqual(js.status_code, 200)

    def test_config_exposes_only_names_and_flags(self) -> None:
        fake_env = {
            "SHELF_FAVORITES": "https://example.com/secret-favorites",
            "SHELF_CURRENTLY_READING": "https://example.com/secret-reading",
            "SHELF_EMPTY": "   ",
            "QUOTES": "https://example.com/secret-quotes",
            "UPDATES": "",
        }
        with patch.dict(os.environ, fake_env, clear=True):
            response = self.client.get("/api/config")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "shelves": ["currently-reading", "favorites"],
                "has_quotes": True,
                "has_timeline": False,
            },
        )
        self.assertNotIn("example.com", response.text)

    def test_root_endpoint_remains_json(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Hello World"})
