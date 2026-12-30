"""Reads a public Letterboxd watchlist."""
import re
import time

import web

def fetch(path):
    time.sleep(1)
    return web.read("https://letterboxd.com" + path).decode("utf-8")

def watchlist(user, get=fetch):
    slugs, path = [], f"/{user}/watchlist/"
    while path:
        page = get(path)
        found = re.findall(r'data-item-slug="([^"]+)"', page)
        if not found:
            raise ValueError(f"no films on {path}")
        slugs += found
        next_link = re.search(r'<a class="next" href="([^"]+)"', page)
        path = next_link.group(1) if next_link else None
    return list(dict.fromkeys(slugs))

def film_ids(slug, get=fetch):
    page = get(f"/film/{slug}/")
    def first(pattern):
        match = re.search(pattern, page)
        return match.group(1) if match else None
    found = {"tmdb_type": first(r'data-tmdb-type="([^"]+)"'),
             "tmdb_id": first(r'data-tmdb-id="(\d+)"'),
             "imdb": first(r'imdb\.com/title/(tt\d+)')}
    if not found["tmdb_type"] or not found["tmdb_id"]:
        raise ValueError(f"no TMDB data on /film/{slug}/")
    return found
