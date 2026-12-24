from typing import TypedDict


class Book(TypedDict):
    title: str
    author: str | None
    author_url: str | None
    rating: str | None
    review: str | None
    tags: list[str]
    book_url: str | None
    cover_url: str | None


class Quote(TypedDict):
    url: str | None
    title: str | None
    author: str | None
    quote: str | None
