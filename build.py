"""Reads, enriches, groups and writes. Publishes nothing if the read fails."""
import concurrent.futures
import datetime
import json
import os
import pathlib
import urllib.error

import addon
import ballot
import circle
import double
import extras
import lessons
import letterboxd
import repertory
import rows
import showtimes
import taste
import themes
import tmdb
import venues

USER = "fruiz123"  # Letterboxd username; its watchlist must be public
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
        for slug, rating in venues.diary(USER).items():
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

NEW_FROM = 2025

def look_up(slugs, cache, today, most):
    """Fetches films not yet cached, a batch at a time, so a long list fills in over days."""
    for slug in [s for s in slugs if s not in cache][:most]:
        try:
            collect([slug], cache, today)
        except (OSError, ValueError):
            cache[slug] = {"day": today, "film": None}

def finder(data, today):
    """Looks up films that lessons and double features name by title, year and director."""
    def find(title, year, director, tmdb_id=None):
        try:
            tmdb_id = tmdb_id or remember(data, ("search", f"{title}|{year}|{director}"), today,
                                          lambda: taste.search(title, year, director))
        except (OSError, KeyError) as error:
            print("named film skipped:", title, type(error).__name__)
            return None
        return resolve(data, today, f"id{tmdb_id}", tmdb_id) if tmdb_id else None
    return find

def fill(data, look=tmdb.summary):
    """Adds plots and backdrops to films stored without them."""
    entries = [e.get("film") or e.get("value", {}).get("film") for part in ("films", "picks") for e in data[part].values()]
    bare = [f for f in entries if f and f.get("imdb") and "overview" not in f]

    def one(film):
        try:
            film.update(look(film["imdb"]))
        except (OSError, ValueError, KeyError) as error:
            return type(error).__name__
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        failed = [note for note in pool.map(one, bare) if note]
    print(f"plots added: {len(bare) - len(failed)}, failed: {len(failed)}")

def older(films, saved):
    """Drops recent releases from the cinema rows, except ones on the watchlist."""
    return [f for f in films if f["year"] < NEW_FROM or f["imdb"] in saved]

def listings(today):
    """What New York cinemas are showing. A failing site is skipped."""
    date = datetime.date.fromordinal(today)
    saved = json.loads((ROOT / "screenings.json").read_text())

    def read(site):
        try:
            here = site(venues.fetch, date) if site in repertory.SITES else site()
            return here, f"{site.__name__}: {len(here)} listings"
        except (OSError, ValueError) as error:
            return [], f"{site.__name__} skipped: {error}"

    sites = (venues.metrograph, venues.ifc) + repertory.SITES
    found = venues.recorded(saved, date.isoformat())
    # Side by side, but each cinema still gets one request at a time.
    with concurrent.futures.ThreadPoolExecutor(len(sites)) as pool:
        for here, note in pool.map(read, sites):
            print(note)
            found += here
    return found

def resolve(data, today, key, tmdb_id, look=tmdb.film):
    """The film for a TMDB id, or None if TMDB has no usable entry."""
    try:
        film = remember(data, ("picks", key), today, lambda: {"film": look(tmdb_id, None)})["film"]
    except (OSError, KeyError) as error:
        print("lookup skipped:", tmdb_id, type(error).__name__)
        return None
    return film if film["imdb"] else None

def identify(data, today, showing):
    """(film, "Cinema Jan 3") pairs, and each film's last screening where every cinema states one."""
    iso = datetime.date.fromordinal(today).isoformat()
    films, dates, lasts = {}, {}, {}
    for listing in showing:
        title, year, venue, director, days, last = showtimes.full(listing)
        if not (year or director):
            continue
        label = f"{title}|{year}" + (f"|{director}" if director else "")
        try:
            tmdb_id = remember(data, ("search", label), today, lambda: taste.search(title, year, director))
        except (OSError, KeyError) as error:
            print("search skipped:", title, type(error).__name__)
            continue
        film = tmdb_id and resolve(data, today, f"id{tmdb_id}", tmdb_id)
        if film:
            films[film["imdb"]] = film
            dates.setdefault((film["imdb"], venue), []).extend(days or ())
            lasts.setdefault(film["imdb"], []).append(last)
    listed = [(films[imdb], f"{venue} {showtimes.next_label(days, iso)}".strip())
              for (imdb, venue), days in dates.items()]
    return listed, {imdb: max(days) for imdb, days in lasts.items() if all(days)}

def playing_again(listed, known):
    """Listed films the user has saved or watched, each with the cinemas showing it."""
    found = {}
    for film, venue in listed:
        if film["imdb"] in known:
            found.setdefault(film["imdb"], (film, []))[1].append(venue)
    return [{**film, "name": f"{film['name']} · {', '.join(dict.fromkeys(where))}"} for film, where in found.values()]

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

def build(data):
    if data.get("version") != 2:
        data.update(version=2, films={}, picks={})
    fill(data)
    slugs = letterboxd.watchlist(USER)
    check_count(len(slugs), data["count"])
    today = datetime.date.today()
    films, unmatched = collect(slugs, data["films"], today.toordinal())
    day = today.toordinal()
    watched = history(data, day)
    showing = listings(day)
    profile = taste.Profile(watched + [(film, None) for film in films])
    listed, last_days = identify(data, day, showing)
    saved = {film["imdb"] for film in films}
    in_town = older(playing_again(listed, profile.seen), saved)
    unseen = older(profile.ranked(listed), saved)
    themed = themes.rows(unseen, set(profile.favourites()))
    entries = json.loads((ROOT / "picks.json").read_text())
    chosen = picks(entries, data.setdefault("picks", {}), day, films)
    recommended = {f["imdb"]: f for f in chosen + by_favourites(data, day, profile) if f["imdb"] not in profile.seen}
    recommended = rows.shuffled(recommended.values(), today.isoformat(), "recommended")
    data["count"] = len(slugs)
    print("playing in New York:", "; ".join(f["name"] for f in in_town) or "none")
    for name, found in themed:
        print(f"{name}: " + ("; ".join(f["name"] for f in found) or "none"))
    print("recommended:", "; ".join(f["name"] for f in recommended) or "none")
    loved = {"directors": set(profile.favourites()),
             "cast": profile.loved_by(watched, "cast"),
             "cinematographers": profile.loved_by(watched, "cinematographers")}
    hidden = set(json.loads((ROOT / "hide.json").read_text()))
    shown = [f for f in films if not hidden & set(f["genres"])]
    best = sorted(shown, key=lambda f: -profile.affinity(f))
    five_stars = rows.shuffled([f for f, rating in watched if rating == 10], today.isoformat(), "five")
    leaving = older(extras.leaving(listed, last_days, today), saved)
    people = circle.refresh(data.setdefault("circle", {}), day, circle.members())
    shared = circle.slugs(people, slugs, data["ratings"])
    look_up([s for name in circle.ROWS for s in shared[name]], data["films"], day,
            int(os.environ.get("CIRCLE_BATCH", 150)))
    circled = circle.build(shared, lambda s: (data["films"].get(s) or {}).get("film"), profile.affinity)
    circled = [(name, older(found, saved) if name == circle.ROWS[3] else found) for name, found in circled]
    find = finder(data, day)
    taught = lessons.all_of(find)
    cinema = [("Leaving Cinemas This Week", leaving), ("Your Films, Now Showing", in_town)] + themed
    home = (cinema + circled
            + [("Recommended for you", recommended), ("Recently added", shown[:20]),
               ("In Season", extras.in_season(shown, today)[:20]),
               ("Tonight", extras.tonight(shown, today)[:20]),
               ("Your Best Bets", best[:20]),
               ("Actors You Love", [f for f in best if loved["cast"] & set(f.get("cast", []))]),
               ("Cinematographers You Love",
                [f for f in best if loved["cinematographers"] & set(f.get("cinematographers", []))]),
               ("Country of the Week", extras.country_of_the_week(shown, today)),
               ("Rewatch Your Five Stars", five_stars[:20])]
            + rows.home(shown, today.isoformat())[1:])
    home = [(name, extras.explain(found, loved)) for name, found in extras.without_repeats(home, limit=25, first=len(cinema) + len(circled))]
    both = {f["imdb"] for name, found in circled if name in (circle.ROWS[0], circle.ROWS[3]) for f in found}
    borrowed = [f for name, found in circled if name == circle.ROWS[3] for f in found[:80]]
    iso = today.isoformat()
    five = ballot.tonight(shown, both, iso)
    ballot.write(ROOT / "web", ROOT / "public", five, shown + borrowed, both, iso)
    favourites = [f for f, rating in watched if (rating or 0) >= 8]
    unwatched = [f for f in shown + [x for x in borrowed if x["imdb"] not in saved] if f["imdb"] not in {w["imdb"] for w, _ in watched}]
    written = double.written(find, {f["imdb"] for f, _ in watched})
    paired = double.from_credits(unwatched, favourites)
    print(f"double features: {len(written)} written, {len(paired)} from credits")
    home.insert(0, ("Double Feature", double.tonight(written, paired, favourites, day)))
    home.insert(0, ("Tonight's Ballot", [{**f, "why": "On tonight's ballot. Vote on your phone."} for f in five]))
    home.insert(0, ("This Week's Lesson", lessons.this_week(taught, today)))  # whole, even if films repeat
    for name, found in home:
        print(f"row {name}: {len(found)}; " + " | ".join(f["name"] for f in found[:4]))
    addon.write(ROOT / "public", home, {"Lesson": taught, **rows.dropdowns(films, today.isoformat())})
    print(f"{len(slugs)} on the watchlist, {len(films)} in rows")
    print("unmatched:", ", ".join(unmatched) or "none")

def main():
    data = json.loads(CACHE.read_text()) if CACHE.exists() else {"count": 0, "films": {}}
    try:
        build(data)
    finally:
        CACHE.write_text(json.dumps(data))  # keep what was fetched even if a later step fails

if __name__ == "__main__":
    main()
