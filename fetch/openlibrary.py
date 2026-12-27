"""fetch/openlibrary.py — disabled by default; metadata-only source."""
from models import Book

def fetch(client):
    return iter(())
