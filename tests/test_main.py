import json
from unittest import TestCase
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from main import app, current_key, quote_key, timeline_key


class CacheEndpointTests(TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_unknown_and_non_shelf_keys_return_404(self) -> None:
        for name in ("unknown", "quote", "timeline"):
            with self.subTest(shelf_name=name):
                response = self.client.get(f"/shelf/{name}")
                self.assertEqual(response.status_code, 404)
                self.assertEqual(
                    response.json(),
                    {"detail": f"{name} is missing from lookup"},
                )

    def test_shelf_cache_miss_stores_full_payload(self) -> None:
        fake_redis = MagicMock()
        fake_redis.get.return_value = None
        books = [{"title": "Dune"}]
        expected = {"count": 1, "books": books}

        with (
            patch("main.redis", fake_redis),
            patch("main.scraper.getShelf", return_value=books) as mocked_shelf,
        ):
            response = self.client.get("/shelf/currently-reading")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        mocked_shelf.assert_called_once_with("currently-reading")
        fake_redis.set.assert_called_once_with(
            current_key,
            json.dumps(expected),
            ex=3600,
        )

    def test_shelf_cache_hit_returns_wrapped_payload(self) -> None:
        fake_redis = MagicMock()
        expected = {"count": 1, "books": [{"title": "Dune"}]}
        fake_redis.get.return_value = json.dumps(expected)

        with (
            patch("main.redis", fake_redis),
            patch("main.scraper.getShelf") as mocked_shelf,
        ):
            response = self.client.get("/shelf/currently-reading")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        mocked_shelf.assert_not_called()

    def test_quote_cache_miss_and_hit(self) -> None:
        fake_redis = MagicMock()
        quote = {"author": "Frank Herbert", "quote": "Fear is the mind-killer."}
        expected = {"quote": quote}

        fake_redis.get.return_value = None
        with (
            patch("main.redis", fake_redis),
            patch("main.scraper.getQuote", return_value=quote),
        ):
            miss = self.client.get("/quote")

        self.assertEqual(miss.status_code, 200)
        self.assertEqual(miss.json(), expected)
        fake_redis.set.assert_called_once_with(
            quote_key,
            json.dumps(expected),
            ex=3600,
        )

        fake_redis.get.return_value = json.dumps(expected)
        with (
            patch("main.redis", fake_redis),
            patch("main.scraper.getQuote") as mocked_quote,
        ):
            hit = self.client.get("/quote")

        self.assertEqual(hit.status_code, 200)
        self.assertEqual(hit.json(), expected)
        mocked_quote.assert_not_called()

    def test_timeline_cache_miss_and_hit(self) -> None:
        fake_redis = MagicMock()
        timeline = [{"date": "Today", "action": "rated a book"}]
        expected = {"count": 1, "timeline": timeline}

        fake_redis.get.return_value = None
        with (
            patch("main.redis", fake_redis),
            patch("main.scraper.getTimeline", return_value=timeline),
        ):
            miss = self.client.get("/timeline")

        self.assertEqual(miss.status_code, 200)
        self.assertEqual(miss.json(), expected)
        fake_redis.set.assert_called_once_with(
            timeline_key,
            json.dumps(expected),
            ex=3600,
        )

        fake_redis.get.return_value = json.dumps(expected)
        with (
            patch("main.redis", fake_redis),
            patch("main.scraper.getTimeline") as mocked_timeline,
        ):
            hit = self.client.get("/timeline")

        self.assertEqual(hit.status_code, 200)
        self.assertEqual(hit.json(), expected)
        mocked_timeline.assert_not_called()

    def test_falls_back_to_scraper_when_redis_errors(self) -> None:
        fake_redis = MagicMock()
        fake_redis.get.side_effect = RuntimeError("redis down")
        fake_redis.set.side_effect = RuntimeError("redis down")
        books = [{"title": "Dune"}]

        with (
            patch("main.redis", fake_redis),
            patch("main.scraper.getShelf", return_value=books),
        ):
            response = self.client.get("/shelf/currently-reading")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"count": 1, "books": books})

    def test_works_without_redis_configured(self) -> None:
        books = [{"title": "Dune"}]

        with (
            patch("main.redis", None),
            patch("main.scraper.getShelf", return_value=books),
        ):
            response = self.client.get("/shelf/currently-reading")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"count": 1, "books": books})
