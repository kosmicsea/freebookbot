# FreeBookBot

A daily-updated index of free ebooks on self-sufficiency, homesteading, and preparedness.

**Site:** https://kosmicsea.github.io/freebookbot/
**Data:** [`data/books.json`](data/books.json)

---

## What this is

FreeBookBot scrapes a handful of public, freely-licensed ebook sources once a day,
scores each title against a keyword list for this niche, and publishes the result
as a static site. Nothing is hosted or re-distributed: every entry links out to the
source that provides it.

## Sources

| Source | Type | Notes |
|---|---|---|
| [Project Gutenberg](https://www.gutenberg.org) via [Gutendex](https://gutendex.com) | Public JSON API | Evergreen classics |
| [Internet Archive](https://archive.org) | Public search API | Pre-1923 texts, USDA bulletins; restricted items excluded |
| [Standard Ebooks](https://standardebooks.org) | Public Atom feed | New releases only |
| Deal-blog RSS feeds | RSS | Time-limited freebies, marked `deal` |

Skipped deliberately: Amazon (scraping is blocked, and the Product Advertising API
needs an Associates account), Smashwords (terms unclear), Open Library (metadata only).

## How it works

fetch/*.py one module per source → Book records classify.py keyword scoring → tag, tier store.py SQLite persistence + JSON export run.py orchestration site/ Astro static site reading data/books.json


- `update-books` runs on a schedule (03:30 UTC daily) and commits `data/books.json`
- `deploy-site` builds the Astro site and publishes it to GitHub Pages
- Both can be triggered manually from the Actions tab

## Scoring

Each title scores on matched keywords (`config.py` → `KEYWORD_WEIGHTS`), with a
bonus when the match is in the title and penalties for negative keywords and spam
patterns. `MIN_SCORE_KEEP = 3` → `keep`, `MIN_SCORE_FEATURE = 5` → `feature`.
RSS items use a lower bar (`MIN_SCORE_RSS = 1`) since they are short posts.

Adjust the weights and thresholds in `config.py` to tune what gets through.

## Local development

```bash
pip install -r requirements.txt
python run.py --dry-run          # fetch + classify, no writes
python run.py                    # full run
python run.py --sources gutenberg

Site:

cd site
npm install
npm run dev
npm run build```

Credits
Built with Lumo, Proton's AI assistant (https://proton.me/lumo), in collaboration with @kosmicsea. The pipeline, classifier, and Astro site were designed and written together in that session.
