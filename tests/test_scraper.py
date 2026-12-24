from unittest import TestCase
from unittest.mock import MagicMock, patch

from scraper import GoodreadsScraper


class GoodreadsScraperTests(TestCase):
    def test_get_shelf_uses_configured_url_for_shelf(self) -> None:
        response = MagicMock()
        response.__enter__.return_value.read.return_value = (
            b"var widget_code = '' var widget_div"
        )
        shelf_urls = {
            "favorites": (
                "https://example.test/widget/favorites?"
                "shelf=favorites&widget_id=favorites-widget"
            ),
            "currently-reading": (
                "https://example.test/widget/currently-reading?"
                "shelf=currently-reading&widget_id=currently-reading-widget"
            ),
        }
        scraper = GoodreadsScraper(
            shelf_urls,
        )

        with patch("scraper.urlopen", return_value=response) as mocked_urlopen:
            for shelf, expected_url in shelf_urls.items():
                self.assertEqual(scraper.getShelf(shelf), [])
                request = mocked_urlopen.call_args.args[0]
                self.assertEqual(request.full_url, expected_url)

    def test_get_shelf_decodes_escaped_apostrophe_in_widget_html(self) -> None:
        response = MagicMock()
        response.__enter__.return_value.read.return_value = (
            b"""var widget_code = '<div class=gr_custom_each_container_1>"""
            b"""<div class=gr_custom_title_1><a>Ranger\\'s Apprentice"""
            b"""<\\/a><\\/div><\\/div>' var widget_div"""
        )
        scraper = GoodreadsScraper(
            {"favorites": "https://example.test/widget/favorites"}
        )

        with patch("scraper.urlopen", return_value=response):
            books = scraper.getShelf("favorites")

        self.assertEqual(len(books), 1)
        self.assertEqual(books[0]["title"], "Ranger's Apprentice")
