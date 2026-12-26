import json
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from upstash_redis import Redis
from fastapi.staticfiles import StaticFiles

from scraper import GoodreadsScraper
from ui import STATIC_DIR, router as ui_router

load_dotenv()

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 3600

scraper = GoodreadsScraper()
app = FastAPI()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(ui_router)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get("/shelf/{shelf_name}")
def get_bookshelf(shelf_name: str) -> dict[str, object]:
    if shelf_name not in shelf_key_lookup:
        raise HTTPException(
            status_code=404,
            detail=f"{shelf_name} is missing from lookup",
        )

    key = shelf_key_lookup[shelf_name]
    cached = _get_cached(key)
    if cached is not None:
        return cached

    books = scraper.getShelf(shelf_name)
    payload: dict[str, object] = {"count": len(books), "books": books}
    _set_cached(key, payload)
    return payload


@app.get("/quote")
def get_quote() -> dict[str, object]:
    cached = _get_cached(quote_key)
    if cached is not None:
        return cached

    quote = scraper.getQuote()
    payload: dict[str, object] = {"quote": quote}
    _set_cached(quote_key, payload)
    return payload


@app.get("/timeline")
def get_timeline() -> dict[str, object]:
    cached = _get_cached(timeline_key)
    if cached is not None:
        return cached

    timeline = scraper.getTimeline()
    payload: dict[str, object] = {"count": len(timeline), "timeline": timeline}
    _set_cached(timeline_key, payload)
    return payload
