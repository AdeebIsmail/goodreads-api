# Goodreads API

A small FastAPI service that fetches Goodreads shelf, quote, and user activity
widget data and returns it as JSON. Responses are optionally cached in Upstash
Redis for 1 hour (`3600` seconds) and fall back to fetching directly from
Goodreads if Redis is not configured or unavailable.

## Requirements

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/)
- _(Optional)_ An [Upstash Redis](https://upstash.com/) database (e.g., via the
  Vercel Marketplace) for caching

## Setup

Install the project dependencies:

```bash
uv sync
```

Create a `.env` file in the project root with the Goodreads widget URLs:

```dotenv
SHELF_FAVORITES=https://www.goodreads.com/review/custom_widget/USER_ID.USER_NAME%27s%20bookshelf:%20favorites?cover_position=left&cover_size=small&num_books=100&order=a&shelf=favorites&show_author=1&show_cover=1&show_rating=1&show_review=1&show_tags=1&show_title=1&sort=date_added&widget_bg_color=FFFFFF&widget_border_width=1&widget_id=FAVORITES_WIDGET_ID&widget_text_color=000000&widget_title_size=medium&widget_width=medium
SHELF_CURRENTLY_READING=https://www.goodreads.com/review/custom_widget/USER_ID.USER_NAME%27s%20bookshelf:%20currently-reading?cover_position=left&cover_size=small&num_books=100&order=a&shelf=currently-reading&show_author=1&show_cover=1&show_rating=1&show_review=1&show_tags=1&show_title=1&sort=date_added&widget_bg_color=FFFFFF&widget_border_width=1&widget_id=CURRENTLY_READING_WIDGET_ID&widget_text_color=000000&widget_title_size=medium&widget_width=medium
QUOTES=https://www.goodreads.com/quotes/widget/USER_ID-USER_NAME?v=2
UPDATES=https://www.goodreads.com/widgets/user_update_widget?height=400&num_updates=100&user=USER_ID&width=250

# Optional: Upstash Redis cache
KV_REST_API_URL=https://YOUR_DB.upstash.io
KV_REST_API_TOKEN=YOUR_UPSTASH_REST_TOKEN
```

Replace `USER_ID`, `USER_NAME`, and each `*_WIDGET_ID` with values from the
corresponding Goodreads widget's script URL. Store one complete URL in
`SHELF_<NAME>` for each shelf; the suffix is the shelf name uppercased, with
hyphens replaced by underscores (for example, `currently-reading` uses
`SHELF_CURRENTLY_READING`). `num_books=100` requests up to 100 books; Goodreads
returns fewer when that shelf contains fewer books.

`KV_REST_API_URL` and `KV_REST_API_TOKEN` are optional. When both are set,
endpoint responses are cached in Upstash Redis. If either is omitted, caching
is disabled and every request fetches live from Goodreads.

The API reads `.env` when it starts. Restart it after changing the file.
Already-exported environment variables take precedence over `.env`, so unset
or update exported `SHELF_<NAME>` values if they are stale.

When deploying to Vercel, add `SHELF_*`, `QUOTES`, `UPDATES`,
`KV_REST_API_URL`, and `KV_REST_API_TOKEN` in **Project → Settings →
Environment Variables** for both **Production** and **Preview** (as needed),
then redeploy.

## Caching

When Upstash Redis is configured, the API uses cache-aside caching with a
1-hour TTL (`CACHE_TTL_SECONDS = 3600`) and stores the full JSON response
payload under these keys:

| Endpoint                       | Redis key                           |
| :----------------------------- | :---------------------------------- |
| `GET /shelf/currently-reading` | `goodreads:shelf:currently-reading` |
| `GET /shelf/favorites`         | `goodreads:shelf:favorites`         |
| `GET /quote`                   | `goodreads:quote`                   |
| `GET /timeline`                | `goodreads:timeline`                |

If reading from or writing to Redis fails, the error is logged as a warning and
the API falls back to fetching from Goodreads instead of returning an error.

## Run locally

```bash
uv run fastapi dev main.py
```

The API is available at <http://127.0.0.1:8000>. Interactive API documentation
is at <http://127.0.0.1:8000/docs>, and the web UI is at
<http://127.0.0.1:8000/ui>.

## Web UI

Open <http://127.0.0.1:8000/ui> while the server is running to browse your
configured Goodreads shelves, featured quote, and activity timeline.

- Shelves configured via `SHELF_*` environment variables appear automatically
  (and you can load any other configured shelf name from the input bar).
- Filter books by title, author, or tag, sort shelves, expand reviews, and
  filter timeline activity by update type.
- Includes light and dark theme support with no external assets or build step.
- `GET /api/config` exposes only configured shelf names and feature flags
  (`has_quotes`, `has_timeline`), never widget URLs.

## Endpoints

### `GET /`

Health-style greeting:

```json
{ "message": "Hello World" }
```

### `GET /shelf/{shelf_name}`

Returns books from the requested Goodreads shelf, including title, author,
rating, review, tags, and available Goodreads links and cover URL. Currently
supported shelf names are defined in `shelf_key_lookup` in `main.py`
(`currently-reading` and `favorites`); other values return `404`.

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
