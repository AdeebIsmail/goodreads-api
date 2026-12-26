import os
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

STATIC_DIR = Path(__file__).resolve().parent / "static"

router = APIRouter()


def list_configured_shelves() -> list[str]:
    """Return configured shelf slugs derived from SHELF_* env var names."""
    shelves = [
        key.removeprefix("SHELF_").lower().replace("_", "-")
        for key, value in os.environ.items()
        if key.startswith("SHELF_") and len(key) > 6 and value.strip()
    ]
    return sorted(set(shelves))


@router.get("/ui", include_in_schema=False)
def serve_ui() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@router.get("/api/config")
def get_ui_config() -> dict[str, object]:
    return {
        "shelves": list_configured_shelves(),
        "has_quotes": bool(os.getenv("QUOTES", "").strip()),
        "has_timeline": bool(os.getenv("UPDATES", "").strip()),
    }
