"""fetch/standardebooks.py — Standard Ebooks, via the public Atom feed."""
from __future__ import annotations
import logging
import re
import xml.etree.ElementTree as ET

from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.standardebooks")

FEED = "https://standardebooks.org/feeds/atom/new-releases"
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
        if l.get("rel") in (None, "alternate"):
            link = l.get("href") or ""
            break
    if not link:
        link = _t(entry.find("atom:id", NS))
    ident = _t(entry.find("atom:id", NS)) or link
    authors = [_t(a.find("atom:name", NS))
               for a in entry.findall("atom:author", NS)]
    summary = _t(entry.find("atom:summary", NS)) or _t(entry.find("atom:content", NS))
    subjects = [c.get("term", "") for c in entry.findall("atom:category", NS)]

    return Book(
        source="standardebooks",
        source_id=ident.rstrip("/").rsplit("/", 1)[-1][:80],
        title=title,
        author=", ".join(a for a in authors if a) or None,
        url=link,
        download_url=None,
        formats=["epub", "html"],
        cover_url=None,
        description=summary[:2000],
        subjects=[s for s in subjects if s],
        language="en",
        pages=None,
        published_year=None,
    )

@register("standardebooks")
def fetch(client: Client):
    try:
        xml = client.get_text(FEED)
        root = ET.fromstring(xml)
    except Exception as exc:
        log.warning("standardebooks feed unavailable: %s", exc)
        return

    entries = root.findall("atom:entry", NS)
    log.info("standardebooks feed returned %d entries", len(entries))
    for e in entries:
        book = _to_book(e)
        if book:
            yield book
