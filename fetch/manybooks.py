"""fetch/manybooks.py — ManyBooks OPDS catalogue (Atom/OPDS)."""
from __future__ import annotations
import logging
import re
import xml.etree.ElementTree as ET

from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.manybooks")

FEED = "http://manybooks.net/opds/"
NS = {"atom": "http://www.w3.org/2005/Atom",
      "dc": "http://purl.org/dc/elements/1.1/"}

def _t(el) -> str:
    if el is None:
        return ""
    return re.sub(r"\s+", " ", (el.text or "")).strip()

def _to_book(entry) -> Book | None:
    title = _t(entry.find("atom:title", NS))
    if not title:
        return None

    link = ""
    for l in entry.findall("atom:link", NS):
        rel = l.get("rel") or ""
        if rel in ("", "alternate", "http://opds-spec.org/acquisition"):
            link = l.get("href") or link
            if rel == "http://opds-spec.org/acquisition":
                break
    ident = _t(entry.find("atom:id", NS)) or link

    authors = [_t(a.find("atom:name", NS)) for a in entry.findall("atom:author", NS)]
    summary = _t(entry.find("atom:summary", NS)) or _t(entry.find("atom:content", NS))
    subjects = [c.get("term", "") for c in entry.findall("atom:category", NS)]

    return Book(
        source="manybooks",
        source_id=ident.rstrip("/").rsplit("/", 1)[-1][:80],
        title=title,
        author=", ".join(a for a in authors if a) or None,
        url=link,
        download_url=None,
        formats=[],
        cover_url=None,
        description=summary[:2000],
        subjects=[s for s in subjects if s],
        language=(_t(entry.find("dc:language", NS)) or "en")[:2],
        pages=None,
        published_year=None,
    )

@register("manybooks")
def fetch(client: Client):
    """Walk the New Titles feed, then the Genres feed if available."""
    feeds = [FEED, FEED + "new/", FEED + "genres/"]
    seen_ids: set[str] = set()
    for feed in feeds:
        try:
            xml = client.get_text(feed)
            root = ET.fromstring(xml)
        except Exception as exc:
            log.warning("manybooks %s failed: %s", feed, exc)
            continue

        entries = root.findall("atom:entry", NS)
        log.info("manybooks %s: %d entries", feed, len(entries))
        for e in entries:
            b = _to_book(e)
            if b and b.uid not in seen_ids:
                seen_ids.add(b.uid)
                yield b
