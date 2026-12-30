"""Reads, enriches, groups and writes. Publishes nothing if the read fails."""
import datetime
import json
import pathlib
import urllib.error

import addon
import letterboxd
import rows
import tmdb

ROOT = pathlib.Path(__file__).parent
CACHE = ROOT / "cache.json"

def check_count(found, previous):
    if found * 2 < previous:
        raise SystemExit(f"read only {found} of {previous} films; keeping the old rows")

def collect(slugs, cache, today, ids=letterboxd.film_ids, look=tmdb.film):
    """today is a day number; cache maps slug to {day, film}."""
    films, unmatched = [], []
    for name in slugs:
        entry = cache.get(name)
        if not entry or today - entry["day"] >= 30:
            try:
                found = ids(name)
                film = None
                if found["tmdb_type"] == "movie" and found["tmdb_id"]:
                    film = look(found["tmdb_id"], found["imdb"])
            except urllib.error.HTTPError as error:
                if error.code != 404:
                    raise
                unmatched.append(name)
                continue
            entry = cache[name] = {"day": today, "film": film}
        if entry["film"] and entry["film"]["imdb"]:
            films.append(entry["film"])
        else:
            unmatched.append(name)
    return films, unmatched

def main():
    data = json.loads(CACHE.read_text()) if CACHE.exists() else {"count": 0, "films": {}}
    slugs = letterboxd.watchlist("fruiz123")
    check_count(len(slugs), data["count"])
    today = datetime.date.today()
    try:
        films, unmatched = collect(slugs, data["films"], today.toordinal())
    finally:
        CACHE.write_text(json.dumps(data))
    data["count"] = len(slugs)
    CACHE.write_text(json.dumps(data))
    addon.write(ROOT / "public", rows.home(films, today.isoformat()), rows.dropdowns(films, today.isoformat()))
    print(f"{len(slugs)} on the watchlist, {len(films)} in rows")
    print("unmatched:", ", ".join(unmatched) or "none")

if __name__ == "__main__":
    main()
