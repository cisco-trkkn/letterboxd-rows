"""Rows from the public Letterboxd pages of people whose taste the user trusts.

Usernames come from the CIRCLE setting, never from the code, and are not printed."""
import os

import letterboxd
import venues

ROWS = ("You Both Want to See", "Loved by Your Circle", "You Loved It, They Want It",
        "Borrowed From Their Watchlist")

def members():
    return os.environ.get("CIRCLE", "").split()

def refresh(store, today, names, watchlist=letterboxd.watchlist, diary=venues.diary):
    """Diaries daily, so ratings build up over time; the long watchlists weekly."""
    for number, name in enumerate(names, 1):
        person = store.setdefault(name, {"ratings": {}, "watchlist": [], "day": 0})
        try:
            person["ratings"].update({slug: r for slug, r in diary(name).items() if r})
            if today - person["day"] >= 7:
                person.update(watchlist=watchlist(name), day=today)
        except (OSError, ValueError) as error:
            print(f"circle member {number} skipped:", type(error).__name__)
        print(f"circle member {number}: {len(person['watchlist'])} saved, {len(person['ratings'])} rated")
    return [store[name] for name in names]

def slugs(people, saved, ratings):
    """Letterboxd slugs for each row. saved is the user's watchlist, ratings what they have watched."""
    wanted = list(dict.fromkeys(slug for p in people for slug in p["watchlist"]))
    loved = list(dict.fromkeys(slug for p in people for slug, r in p["ratings"].items() if r >= 8))
    known = set(saved) | set(ratings)
    return {ROWS[0]: [s for s in wanted if s in set(saved)],
            ROWS[1]: [s for s in loved if s not in ratings],
            ROWS[2]: [s for s in wanted if ratings.get(s, 0) >= 8],
            ROWS[3]: [s for s in wanted if s not in known]}

def build(found, film_of, affinity):
    """film_of returns a film or None. Borrowed films are ranked by the user's own taste."""
    why = dict(zip(ROWS, ("On both your watchlists", "Rated four stars or more in your circle",
                          "You rated this highly and they want to see it", "On your circle's watchlist")))
    result = []
    for name in ROWS:
        films = [{**film, "why": why[name]} for film in map(film_of, found[name]) if film]
        if name == ROWS[3]:
            films = sorted((f for f in films if affinity(f) > 0), key=lambda f: -affinity(f))
        result.append((name, films))
    return result
