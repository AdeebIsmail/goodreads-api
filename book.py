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
