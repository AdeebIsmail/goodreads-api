import re
from pathlib import Path
from typing import TypedDict

from bs4 import BeautifulSoup, Tag
from fastapi import FastAPI

app = FastAPI()


class Book(TypedDict):
    title: str
    author: str | None
    author_url: str | None
    rating: str | None
    review: str | None
    tags: list[str]
    book_url: str | None
    cover_url: str | None


def _string_attribute(tag: Tag | None, name: str) -> str | None:
    if tag is None:
        return None
    value = tag.get(name)
    return value if isinstance(value, str) else None


def scrape(html_path: Path = Path(__file__).with_name("index.html")) -> list[Book]:
    """Extract book details from the Goodreads widget markup in index.html."""
    soup = BeautifulSoup(html_path.read_text(encoding="utf-8"), "html.parser")
    books: list[Book] = []
    book_entries = soup.find_all(
        "div", class_=re.compile(r"^gr_custom_each_container_")
    )
    for book in book_entries:
        title_section = _find_class_prefix(book, "gr_custom_title_")
        title_link = title_section.find("a") if title_section else None
        cover_section = _find_class_prefix(
            book, "gr_custom_book_container_")
        cover_image = cover_section.find("img") if cover_section else None
        if title_link:
            title = title_link.get_text(" ", strip=True)
        elif cover_image:
            title = _string_attribute(cover_image, "alt") or ""
        else:
            title = ""
        if not title:
            continue

        author_section = _find_class_prefix(book, "gr_custom_author_")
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
        rating_section = _find_class_prefix(book, "gr_custom_rating_")
        rating_element = rating_section.find(
            "span") if rating_section else None
        review_section = _find_class_prefix(book, "gr_custom_review_")
        tags_section = _find_class_prefix(book, "gr_custom_tags_")
        raw_tags = ""
        if tags_section:
            raw_tags = re.sub(
                r"^tagged:\s*",
                "",
                tags_section.get_text(" ", strip=True),
                flags=re.IGNORECASE,
            )
        review = (
            review_section.get_text(" ", strip=True) if review_section else ""
        )

        books.append(
            Book(
                title=title,
                author=author or None,
                author_url=_string_attribute(author_link, "href"),
                rating=_string_attribute(rating_element, "title"),
                review=review or None,
                tags=[tag.strip()
                      for tag in raw_tags.split(",") if tag.strip()],
                book_url=_string_attribute(title_link, "href"),
                cover_url=_string_attribute(cover_image, "src"),
            )
        )

    return books


def _find_class_prefix(container: Tag, prefix: str) -> Tag | None:
    return container.find(class_=re.compile(rf"^{re.escape(prefix)}"))


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get("/books")
def get_books() -> dict[str, object]:
    books = scrape()
    return {"count": len(books), "books": books}
