"""add_book.py — paste an Amazon link, get a manual.json entry."""
import json
import re
import sys
from pathlib import Path

MANUAL = Path(__file__).resolve().parent.parent / "data" / "manual.json"

def main():
    url = input("Paste the Amazon URL (or full link): ").strip()
    if not url:
        return

    # Amazon links look like .../dp/ASIN or .../gp/product/ASIN
    m = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", url)
    if not m:
        print("Couldn't find an ASIN in that URL — is it a book page?")
        return
    asin = m.group(1)

    title = input("Title: ").strip()
    author = input("Author: ").strip()
    desc = input("Description / why it's relevant: ").strip()
    tags = input("Tags (comma separated, e.g. survival, skills): ").strip()

    entry = {
        "title": title,
        "author": author or None,
        "url": f"https://www.amazon.com/dp/{asin}",
        "description": desc,
        "tags": [t.strip() for t in tags.split(",") if t.strip()] or [],
        "source": "manual",
    }

    if MANUAL.exists():
        data = json.loads(MANUAL.read_text())
    else:
        data = []
    data.append(entry)
    MANUAL.parent.mkdir(parents=True, exist_ok=True)
    MANUAL.write_text(json.dumps(data, indent=2) + "\n")
    print(f"Added. manual.json now has {len(data)} entries.")

if __name__ == "__main__":
    main()
