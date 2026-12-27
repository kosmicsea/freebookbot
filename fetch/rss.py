"""fetch/rss.py — deal-blog RSS feeds (rotating freebies)."""
from __future__ import annotations
import logging
import re
import xml.etree.ElementTree as ET

from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.rss")

FEEDS = {
    "knd": "https://kindlenationdaily.com/feed/",
    "pixelofink": "https://pixelofink.com/feed/",
    "ebookfriendly": "https://ebookfriendly.com/feed/",
    "theebookreader": "https://blog.the-ebook-reader.com/feed/",
}

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "dc": "http://purl.org/dc/elements/1.1/",
    "content": "http://purl.org/rss/1.0/modules/content/",
}


def _text(el) -> str:
    if el is None:
        return ""
    return re.sub(r"<[^>]+>", " ", el.text or "").strip()


def _to_book(item, feed_name: str) -> Book | None:
    title = _text(item.find("title")).replace("&#8217;", "'")
    if not title:
        return None
    link = _text(item.find("link")) or (_text(item.find("guid")) or "")
    desc = _text(item.find("description"))
    if not desc:
        desc = _text(item.find("content:encoded", NS))

    guid = _text(item.find("guid")) or link
    return Book(
        source=f"rss:{feed_name}",
        source_id=str(abs(hash(guid)))[:16],
        title=title,
        author=None,
        url=link,
        description=desc[:2000],
        subjects=[],
        language="en",
        formats=[],
    )


@register("rss")
def fetch(client: Client):
    total = 0
    for name, url in FEEDS.items():
        try:
            xml = client.get_text(url)
            root = ET.fromstring(xml)
        except Exception as exc:
            log.warning("rss %s failed: %s", name, exc)
            continue

        items = root.findall(".//item")
        log.info("rss %s: %d items", name, len(items))
        for item in items:
            book = _to_book(item, name)
            if book:
                total += 1
                yield book
    log.info("rss yielded %d items", total)
