"""fetch/unglue.py — Unglue.it OPDS, Creative Commons / crowdfunded free books."""
from __future__ import annotations
import logging
import re
import xml.etree.ElementTree as ET

from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.unglue")

FEEDS = [
    "https://unglue.it/api/opds/all/?order_by=newest",
    "https://unglue.it/api/opds/kw.Nonfiction/",
]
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
        href = l.get("href") or ""
        if rel in ("", "alternate"):
            link = href
        elif rel == "http://opds-spec.org/acquisition" and not link:
            link = href
    ident = _t(entry.find("atom:id", NS)) or link

    authors = [_t(a.find("atom:name", NS)) for a in entry.findall("atom:author", NS)]
    summary = _t(entry.find("atom:summary", NS)) or _t(entry.find("atom:content", NS))
    subjects = [c.get("term", "") for c in entry.findall("atom:category", NS)]

    return Book(
        source="unglue",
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

@register("unglue")
def fetch(client: Client):
    for feed in FEEDS:
        try:
            xml = client.get_text(feed)
            root = ET.fromstring(xml)
        except Exception as exc:
            log.warning("unglue %s failed: %s", feed, exc)
            continue
        entries = root.findall("atom:entry", NS)
        log.info("unglue %s: %d entries", feed, len(entries))
        for e in entries:
            b = _to_book(e)
            if b:
                yield b
