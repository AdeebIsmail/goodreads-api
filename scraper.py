import json
import os
import re
from urllib.parse import quote
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup, Tag

from schemas import Book, Quote


class GoodreadsScraper:
    def __init__(self, shelf_url_template: str | None = None) -> None:
        if shelf_url_template is None:
            shelf_url_template = os.getenv("SHELF")
        if shelf_url_template is None:
            raise ValueError("SHELF is not set in the environment")

        self.shelf_url_template = shelf_url_template

    def getShelf(self, shelf: str) -> list[Book]:
        """Extract books from the Goodreads widget."""
        shelf_url = self.shelf_url_template.format(shelf=quote(shelf, safe=""))

        request = Request(shelf_url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=20) as response:
            script_text = response.read().decode("utf-8")

        match = re.search(
            r"var\s+widget_code\s*=\s*'(.*?)'\s*var\s+widget_div",
            script_text,
            re.DOTALL,
        )
        if match is None:
            raise ValueError(
                "Goodreads widget response did not contain widget HTML"
            )
        widget_html = json.loads(f'"{match.group(1)}"')
        soup = BeautifulSoup(widget_html, "html.parser")

        books: list[Book] = []
        book_entries = soup.find_all(
            "div", class_=re.compile(r"^gr_custom_each_container_")
        )
        for book in book_entries:
            title_section = self._find_class_prefix(book, "gr_custom_title_")
            title_link = title_section.find("a") if title_section else None
            cover_section = self._find_class_prefix(
                book, "gr_custom_book_container_"
            )
            cover_image = cover_section.find("img") if cover_section else None
            if title_link:
                title = title_link.get_text(" ", strip=True)
            elif cover_image:
                title = self._string_attribute(cover_image, "alt") or ""
            else:
                title = ""
            if not title:
                continue

            author_section = self._find_class_prefix(book, "gr_custom_author_")
            author_link = author_section.find("a") if author_section else None
            if author_link:
                author = author_link.get_text(" ", strip=True)
            elif author_section:
                author = re.sub(
                    r"^by\s+",
                    "",
                    author_section.get_text(" ", strip=True),
                    flags=re.IGNORECASE,
                )
            else:
                author = None
            rating_section = self._find_class_prefix(book, "gr_custom_rating_")
            rating_element = rating_section.find(
                "span") if rating_section else None
            review_section = self._find_class_prefix(book, "gr_custom_review_")
            tags_section = self._find_class_prefix(book, "gr_custom_tags_")
            raw_tags = ""
            if tags_section:
                raw_tags = re.sub(
                    r"^tagged:\s*",
                    "",
                    tags_section.get_text(" ", strip=True),
                    flags=re.IGNORECASE,
                )
            review = (
                review_section.get_text(" ", strip=True)
                if review_section
                else ""
            )

            books.append(
                Book(
                    title=title,
                    author=author or None,
                    author_url=self._string_attribute(author_link, "href"),
                    rating=self._string_attribute(rating_element, "title"),
                    review=review or None,
                    tags=[
                        tag.strip()
                        for tag in raw_tags.split(",")
                        if tag.strip()
                    ],
                    book_url=self._string_attribute(title_link, "href"),
                    cover_url=self._string_attribute(cover_image, "src"),
                )
            )

        return books

    def _string_attribute(self, tag: Tag | None, name: str) -> str | None:
        if tag is None:
            return None
        value = tag.get(name)
        return value if isinstance(value, str) else None

    def _find_class_prefix(self, container: Tag, prefix: str) -> Tag | None:
        return container.find(class_=re.compile(rf"^{re.escape(prefix)}"))

    def getQuote(self) -> Quote:
        """Fetch the quote text from the Goodreads quotes widget."""
        quote_url = os.getenv("QUOTES")
        if quote_url is None:
            raise ValueError("QUOTES is not set in the environment")
        request = Request(quote_url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=20) as response:
            script_text = response.read().decode("utf-8")

        match = re.search(
            r"""document\.getElementById\(['"]gr_quote_body['"]\)\.innerHTML\s*=\s*'((?:\\.|[^'\\])*)';""",
            script_text,
            re.DOTALL,
        )
        if match is None:
            raise ValueError(
                "Quote text was not found in the Goodreads response")

        quote_html = json.loads(f'"{match.group(1)}"')
        soup = BeautifulSoup(quote_html, "html.parser")
        link = soup.find("a")

        if link is not None:
            url = self._string_attribute(link, "href")
            title = self._string_attribute(link, "title")
            author = link.getText()
            quote = soup.getText().strip().split("\n")[0]
            quote = quote.removeprefix("“").removesuffix("”")

            return Quote(url=url, title=title, author=author, quote=quote)

        return Quote(url=None, title=None, author=None, quote=None)
