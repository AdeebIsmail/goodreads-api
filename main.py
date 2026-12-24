from dotenv import load_dotenv
from fastapi import FastAPI

from scraper import GoodreadsScraper

load_dotenv()

scraper = GoodreadsScraper()
app = FastAPI()


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get("/shelf/{shelf_name}")
def get_bookshelf(shelf_name: str) -> dict[str, object]:
    books = scraper.getShelf(shelf_name)
    return {"count": len(books), "books": books}


@app.get("/quote")
def get_quote() -> dict[str, object]:
    quote = scraper.getQuote()
    return {"quote": quote}


@app.get("/timeline")
def get_timeline() -> dict[str, object]:
    timeline = scraper.getTimeline()
    return {"count": len(timeline), "timeline": timeline}
