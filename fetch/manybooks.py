"""fetch/manybooks.py — ManyBooks OPDS, walking into the new-titles feed."""
from __future__ import annotations
import logging
import re
import xml.etree.ElementTree as ET

from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.manybooks")

ROOT = "https://manybooks.net/opds/"
NS = {"atom": "http://www.w3.org/2005/Atom",
      "dc": "http://purl.org/dc/elements/1.1/"}

def _t(el) -> str:
    if el is None:
        return ""
    return re.sub(r"\s+", " ", (el.text or "")).strip()

def _links(entry):
    out = []
    for l in entry.findall("atom:link", NS):
        out.append((l.get("rel") or "", l.get("href") or "", l.get("type") or ""))
    return out

def _to_book(entry) -> Book | None:
    title = _t(entry.find("atom:title", NS))
    if not title:
        return None
    ident = _t(entry.find("atom:id", NS))
    links = _links(entry)
    # Acquisition links are the real book entries; navigation links point to
    # other feeds. Require an acquisition link so genre listings are skipped.
    acq = [h for rel, h, _ in links if "acquisition" in rel]
    if not acq:
        return None
    url = acq[0]

    authors = [_t(a.find("atom:name", NS)) for a in entry.findall("atom:author", NS)]
    summary = _t(entry.find("atom:summary", NS)) or _t(entry.find("atom:content", NS))
    subjects = [c.get("term", "") for c in entry.findall("atom:category", NS)]

    return Book(
        source="manybooks",
        source_id=(ident or url).rstrip("/").rsplit("/", 1)[-1][:80],
        title=title,
        author=", ".join(a for a in authors if a) or None,
        url=url,
        download_url=None,
        formats=[],
        cover_url=None,
        description=summary[:2000],
        subjects=[s for s in subjects if s],
        language="en",
        pages=None,
        published_year=None,
    )

@register("manybooks")
def fetch(client: Client):
    """Root feed lists shelves; follow each into its entries."""
    try:
        root = ET.fromstring(client.get_text(ROOT))
    except Exception as exc:
        log.warning("manybooks root failed: %s", exc)
        return

    shelves = []
    for e in root.findall("atom:entry", NS):
        for rel, href, typ in _links(e):
            if "acquisition" in rel:
                continue
            if href and href not in shelves:
                shelves.append(href)
    # Prefer the new-titles and genre shelves; skip author/title A-Z dumps.
    shelves = [s for s in shelves if "author" not in s.lower() and "title" not in s.lower()][:20]
    log.info("manybooks: %d shelves to walk", len(shelves))

    seen: set[str] = set()
    for shelf in shelves:
        try:
            feed = ET.fromstring(client.get_text(shelf))
        except Exception as exc:
            log.warning("manybooks shelf %s failed: %s", shelf, exc)
            continue
        entries = feed.findall("atom:entry", NS)
        books = [b for b in (_to_book(e) for e in entries) if b]
        log.info("manybooks %s: %d entries, %d books", shelf, len(entries), len(books))
        for b in books:
            if b.uid not in seen:
                seen.add(b.uid)
                yield b
