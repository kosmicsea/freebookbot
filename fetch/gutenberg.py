"""fetch/gutenberg.py — Gutendex API, with the Project Gutenberg CSV as fallback."""
from __future__ import annotations
import csv
import logging
from pathlib import Path

from config import GUTENBERG_QUERIES, MAX_PAGES_PER_SOURCE, LANGUAGES, ROOT
from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.gutenberg")

API = "https://gutendex.com/books"
CSV_PATH = ROOT / "data" / "cache" / "pg_catalog.csv"

SUPPORTED_FORMATS = {
    "application/epub+zip": "epub",
    "text/html": "html",
    "application/pdf": "pdf",
    "text/plain; charset=utf-8": "txt",
    "text/plain; charset=us-ascii": "txt",
    "text/plain": "txt",
}

def _from_gutendex(d: dict) -> Book:
    authors = [a.get("name") for a in d.get("authors", []) if a.get("name")]
    subjects = list(d.get("subjects", [])) + list(d.get("bookshelves", []))
    fmts: list[str] = []
    download_url = None
    for mime, url in (d.get("formats") or {}).items():
        f = SUPPORTED_FORMATS.get(mime)
        if f and f not in fmts:
            fmts.append(f)
        if f == "epub" and not download_url:
            download_url = url
    if not download_url:
        download_url = (d.get("formats") or {}).get("text/html")
    return Book(
        source="gutenberg",
        source_id=str(d["id"]),
        title=(d.get("title") or "").strip(),
        author=", ".join(authors) or None,
        url=f"https://www.gutenberg.org/ebooks/{d['id']}",
        download_url=download_url,
        formats=fmts,
        cover_url=(d.get("formats") or {}).get("image/jpeg"),
        description="; ".join(subjects),
        subjects=subjects,
        language=(d.get("languages") or ["en"])[0][:2],
        pages=None,
        published_year=None,
    )

def _via_api(client: Client):
    found = 0
    seen: set[str] = set()
    for query in GUTENBERG_QUERIES:
        page = 1
        while page <= MAX_PAGES_PER_SOURCE:
            data = client.get_json(
                API,
                params={"search": query, "languages": ",".join(LANGUAGES), "page": page},
            )
            results = data.get("results") or []
            if not results:
                break
            for item in results:
                gid = str(item.get("id"))
                if gid in seen:
                    continue
                seen.add(gid)
                found += 1
                yield _from_gutendex(item)
            if not data.get("next"):
                break
            page += 1
    log.info("gutendex yielded %d books", found)
    return found

def _via_csv():
    if not CSV_PATH.exists():
        log.warning("no local catalogue at %s", CSV_PATH)
        return
    with CSV_PATH.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        n = 0
        for row in reader:
            title = (row.get("Title") or "").strip()
            if not title:
                continue
            authors = (row.get("Authors") or "").strip()
            subjects = [s.strip() for s in (row.get("Subjects") or "").split(";") if s.strip()]
            ident = (row.get("Text#") or "").strip()
            if not ident:
                continue
            n += 1
            yield Book(
                source="gutenberg",
                source_id=ident,
                title=title,
                author=authors or None,
                url=f"https://www.gutenberg.org/ebooks/{ident}",
                download_url=None,
                formats=[],
                cover_url=f"https://www.gutenberg.org/cache/epub/{ident}/pg{ident}.cover.medium.jpg",
                description="; ".join(subjects),
                subjects=subjects,
                language=(row.get("Language") or "en")[:2],
                pages=None,
                published_year=None,
            )
        log.info("gutenberg CSV yielded %d books", n)

@register("gutenberg")
def fetch(client: Client):
    try:
        yielded = 0
        for b in _via_api(client):
            yielded += 1
            yield b
        if yielded > 0:
            return
    except Exception as exc:
        log.warning("gutendex failed (%s); falling back to CSV", exc)

    for b in _via_csv():
        yield b
