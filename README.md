# Goodreads API

A small FastAPI service that fetches Goodreads shelf, quote, and user activity
widget data and returns it as JSON. Data is fetched from Goodreads when an
endpoint is requested; the service does not store or cache results.

## Requirements

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/)

## Setup

Install the project dependencies:

```bash
uv sync
```

Create a `.env` file in the project root with the Goodreads widget URLs:

```dotenv
SHELF=https://www.goodreads.com/review/custom_widget/USER_ID.USER_NAME%27s%20bookshelf:%20{shelf}?cover_position=left&cover_size=small&num_books=100&order=a&shelf={shelf}&show_author=1&show_cover=1&show_rating=1&show_review=1&show_tags=1&show_title=1&sort=date_added&widget_bg_color=FFFFFF&widget_border_width=1&widget_id=WIDGET_ID&widget_text_color=000000&widget_title_size=medium&widget_width=medium
QUOTES=https://www.goodreads.com/quotes/widget/USER_ID-USER_NAME?v=2
UPDATES=https://www.goodreads.com/widgets/user_update_widget?height=400&num_updates=100&user=USER_ID&width=250
```

Replace `USER_ID`, `USER_NAME`, and `WIDGET_ID` with values from the same
Goodreads widget URL. The `widget_id` identifies that widget; using a different
widget ID can return a different shelf even when the `shelf` query parameter
looks correct. In `SHELF`, keep `{shelf}` in both the bookshelf name and the
`shelf` query parameter. `num_books=100` requests up to 100 books; Goodreads
returns fewer when the selected shelf contains fewer books.

The API reads `.env` when it starts. Restart it after changing the file.
Already-exported environment variables take precedence over `.env`, so unset
or update an exported `SHELF` value if it points to an old widget URL.

## Run locally

```bash
uv run fastapi dev main.py
```

The API is available at <http://127.0.0.1:8000>. Interactive API documentation
is at <http://127.0.0.1:8000/docs>.

## Endpoints

### `GET /`

Health-style greeting:

```json
{"message": "Hello World"}
```

### `GET /shelf/{shelf_name}`

Returns books from the requested Goodreads shelf, including title, author,
rating, review, tags, and available Goodreads links and cover URL.

```bash
curl http://127.0.0.1:8000/shelf/favorites
```

Response shape:

```json
{
  "count": 1,
  "books": [
    {
      "title": "Book title",
      "author": "Author name",
      "author_url": "https://www.goodreads.com/author/show/...",
      "rating": "it was amazing",
      "review": null,
      "tags": ["favorites"],
      "book_url": "https://www.goodreads.com/review/show/...",
      "cover_url": "https://i.gr-assets.com/images/..."
    }
  ]
}
```

### `GET /quote`

Returns the quote provided by the configured Goodreads quotes widget:

```json
{
  "quote": {
    "url": "https://www.goodreads.com/author/show/...",
    "title": "Author quotes",
    "author": "Author name",
    "quote": "Quote text"
  }
}
```

### `GET /timeline`

Returns recent updates from the Goodreads user updates widget. Each entry can
include its date, activity, book and author details, rating, or quote details,
depending on the update type.

```json
{
  "count": 1,
  "timeline": [
    {
      "date": "December 15",
      "action": "rated a book",
      "book_title": "Book title",
      "book_url": "https://www.goodreads.com/book/show/...",
      "author": "Author name",
      "author_url": "https://www.goodreads.com/author/show/...",
      "cover_url": "https://i.gr-assets.com/images/...",
      "rating": "it was amazing",
      "quote": null,
      "quote_url": null
    }
  ]
}
```

## Notes

- Goodreads must be reachable from the machine running the API.
- Goodreads widget output and availability are controlled by Goodreads and may
  change; parsing depends on the widget markup/script format.
- Keep any private configuration in `.env`; do not commit secrets.
