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


class TimelineEntry(TypedDict):
    date: str | None
    action: str | None
    book_title: str | None
    book_url: str | None
    author: str | None
    author_url: str | None
    cover_url: str | None
    rating: str | None
    quote: str | None
    quote_url: str | None
