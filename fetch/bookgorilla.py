"""fetch/bookgorilla.py — Book Gorilla deals page, free items only."""
from __future__ import annotations
import logging
import re

from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.bookgorilla")

LISTING = "https://www.bookgorilla.com/deals"
# A card is kept only if it states a zero price.
FREE_PATTERNS = (
    re.compile(r"today'?s\s*bargain price:\s*\$?0\.00", re.I),
    re.compile(r"\bFREE\b"),
)

CARD_RE = re.compile(r'<div class="deal[^"]*".*?</div>', re.S | re.I)
TITLE_RE = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
TAG_RE = re.compile(r"<[^>]+>")


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", s or "")).strip()


def _cards(html: str) -> list[str]:
    """Split the page into per-book chunks.

    Book Gorilla's markup changes; this looks for the repeated blocks that
    contain a price line. If it finds nothing, the fetcher yields nothing
    rather than guessing.
    """
    # Each card has a "Categories:" line and a price line.
    parts = re.split(r'(?=<div[^>]*(?:class="[^"]*(?:deal|book)[^"]*"))', html)
    return [p for p in parts if "Categories:" in p and ("Price" in p or "FREE" in p)]


def _to_book(chunk: str) -> Book | None:
    text = _clean(chunk)
    if not any(p.search(text) for p in FREE_PATTERNS):
        return None

    m = TITLE_RE.search(chunk)
    if not m:
        return None
    url, title = m.group(1), _clean(m.group(2))
    if not title:
        return None
    if url.startswith("/"):
        url = "https://www.bookgorilla.com" + url

    return Book(
        source="bookgorilla",
        source_id=str(abs(hash(url)))[:16],
        title=title,
        author=None,
        url=url,
        description=text[:2000],
        subjects=[],
        language="en",
        formats=[],
    )


@register("bookgorilla")
def fetch(client: Client):
    try:
        html = client.get_text(LISTING)
    except Exception as exc:
        log.warning("bookgorilla unavailable: %s", exc)
        return

    cards = _cards(html)
    log.info("bookgorilla: %d candidate cards", len(cards))
    kept = 0
    for c in cards:
        b = _to_book(c)
        if b:
            kept += 1
            yield b
    log.info("bookgorilla yielded %d free items", kept)
