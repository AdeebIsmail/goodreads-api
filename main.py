from dotenv import load_dotenv
from fastapi import FastAPI

from scraper import scrape

load_dotenv()

app = FastAPI()


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get("/shelf/{shelf_name}")
def get_bookshelf(shelf_name: str) -> dict[str, object]:
    books = scrape(shelf_name)
    return {"count": len(books), "books": books}
