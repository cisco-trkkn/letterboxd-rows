"""Reads, enriches, groups and writes. Publishes nothing if the read fails."""
import datetime
import json
import pathlib
import urllib.error

import addon
import letterboxd
import rows
import taste
import tmdb
import venues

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

def picks(entries, cache, today, listed, look=tmdb.film):
    """Hand-chosen films from picks.json, minus any now on the watchlist."""
    on_watchlist = {f["imdb"] for f in listed}
    films = []
    for pick in entries:
        key = str(pick["tmdb_id"])
        entry = cache.get(key)
        if not entry or today - entry["day"] >= 30:
            entry = cache[key] = {"day": today, "film": look(pick["tmdb_id"], None)}
        if entry["film"]["imdb"] and entry["film"]["imdb"] not in on_watchlist:
            films.append(entry["film"])
    return films

def remember(data, key, today, make):
    """A looked-up value, kept for 30 days."""
    entry = data.setdefault(key[0], {}).get(key[1])
    if not entry or today - entry["day"] >= 30:
        entry = data[key[0]][key[1]] = {"day": today, "value": make()}
    return entry["value"]

def history(data, today):
    """Watched films with ratings: the saved snapshot plus whatever the diary shows since."""
    ratings = json.loads((ROOT / "ratings.json").read_text())
    ratings.update(data.get("ratings", {}))
    for slug in json.loads((ROOT / "watched.json").read_text()) + data.get("watched", []):
        ratings.setdefault(slug, 0)
    try:
        for slug, rating in venues.diary("fruiz123").items():
            ratings[slug] = rating or ratings.get(slug, 0)
    except (OSError, ValueError) as error:
        print("diary skipped:", error)
    data["ratings"] = ratings
    watched = []
    for slug, rating in ratings.items():
        try:
            watched += [(film, rating or None) for film in collect([slug], data["films"], today)[0]]
        except (OSError, ValueError) as error:
            print("watched film skipped:", error)
    return watched

def listings(today):
    """What New York cinemas are showing. A failing site is skipped."""
    saved = json.loads((ROOT / "screenings.json").read_text())
    found = venues.recorded(saved, datetime.date.fromordinal(today).isoformat())
    for site in (venues.metrograph, venues.ifc):
        try:
            found += site()
        except (OSError, ValueError) as error:
            print(f"{site.__name__} skipped:", error)
    return found

def resolve(data, today, key, tmdb_id, look=tmdb.film):
    """The film for a TMDB id, or None if TMDB has no usable entry."""
    try:
        film = remember(data, ("picks", key), today, lambda: {"film": look(tmdb_id, None)})["film"]
    except (OSError, KeyError) as error:
        print("lookup skipped:", tmdb_id, type(error).__name__)
        return None
    return film if film["imdb"] else None

def unseen_in_town(data, today, showing, profile):
    found = []
    for title, year, venue in showing:
        if not year:
            continue
        try:
            tmdb_id = remember(data, ("search", f"{title}|{year}"), today, lambda: taste.search(title, year))
        except OSError as error:
            print("search skipped:", title, type(error).__name__)
            continue
        film = tmdb_id and resolve(data, today, f"id{tmdb_id}", tmdb_id)
        if film:
            found.append((film, venue))
    return profile.might_like(found)

def by_favourites(data, today, profile, directors=15, each=2):
    """Unseen films by the directors rated highest, a different pick each day."""
    iso = datetime.date.fromordinal(today).isoformat()
    films = []
    for name in profile.favourites()[:directors]:
        try:
            ids = remember(data, ("directors", name), today, lambda: taste.filmography(name, iso))
        except OSError as error:
            print("director skipped:", name, type(error).__name__)
            continue
        taken = 0
        for tmdb_id in rows.shuffled(ids, iso, name):
            film = resolve(data, today, f"id{tmdb_id}", tmdb_id)
            if film and film["imdb"] not in profile.seen:
                films.append(film)
                taken += 1
            if taken == each:
                break
    return films

def main():
    data = json.loads(CACHE.read_text()) if CACHE.exists() else {"count": 0, "films": {}}
    slugs = letterboxd.watchlist("fruiz123")
    check_count(len(slugs), data["count"])
    today = datetime.date.today()
    try:
        films, unmatched = collect(slugs, data["films"], today.toordinal())
    finally:
        CACHE.write_text(json.dumps(data))
    day = today.toordinal()
    watched = history(data, day)
    showing = listings(day)
    in_town = venues.playing(showing, films + [film for film, _ in watched])
    profile = taste.Profile(watched + [(film, None) for film in films])
    might_like = unseen_in_town(data, day, showing, profile)
    entries = json.loads((ROOT / "picks.json").read_text())
    chosen = picks(entries, data.setdefault("picks", {}), day, films)
    recommended = {f["imdb"]: f for f in chosen + by_favourites(data, day, profile) if f["imdb"] not in profile.seen}
    recommended = rows.shuffled(recommended.values(), today.isoformat(), "recommended")
    data["count"] = len(slugs)
    CACHE.write_text(json.dumps(data))
    print("playing in New York:", "; ".join(f["name"] for f in in_town) or "none")
    print("you might like:", "; ".join(f["name"] for f in might_like) or "none")
    print("recommended:", "; ".join(f["name"] for f in recommended) or "none")
    home = [("Playing in New York", in_town), ("In New York: you might like", might_like),
            ("Recommended for you", recommended)] + rows.home(films, today.isoformat())
    addon.write(ROOT / "public", home, rows.dropdowns(films, today.isoformat()))
    print(f"{len(slugs)} on the watchlist, {len(films)} in rows")
    print("unmatched:", ", ".join(unmatched) or "none")

if __name__ == "__main__":
    main()
