"""fetch/manual.py — hand-curated entries from data/manual.json."""
from __future__ import annotations
import json
import logging

from config import ROOT
from models import Book
from . import Client, register

log = logging.getLogger("freebookbot.fetch.manual")

MANUAL = ROOT / "data" / "manual.json"

@register("manual")
def fetch(client: Client):
    if not MANUAL.exists():
        return
    try:
        items = json.loads(MANUAL.read_text())
    except Exception as exc:
        log.warning("manual.json unreadable: %s", exc)
        return
    log.info("manual: %d entries", len(items))
    for d in items:
        title = (d.get("title") or "").strip()
        url = (d.get("url") or "").strip()
        if not title or not url:
            continue
        yield Book(
            source="manual",
            source_id=str(abs(hash(url)))[:16],
            title=title,
            author=(d.get("author") or None),
            url=url,
            description=(d.get("description") or "")[:2000],
            subjects=list(d.get("tags") or []),
            language="en",
            formats=[],
        )
