"""Ranks unseen films by how they compare with what the user rated and saved."""
import collections
import json
import os
import urllib.parse

import venues
import web

WEIGHT = {10: 3, 9: 2, 8: 1, 7: 0.3, 6: -0.4, 5: -0.9, 4: -1.5, 3: -2, 2: -2, 1: -2}
SAVED = 0.5  # on the watchlist, or watched without a rating
MULTIPLY = {"directors": 2.5, "keywords": 2, "genres": 0.7, "countries": 0.7, "decade": 0.5}

def features(film):
    for kind in ("directors", "keywords", "genres", "countries"):
        for value in film[kind]:
            yield kind, value
    yield "decade", film["year"] // 10

class Profile:
    """rated is a list of (film, rating out of 10 or None)."""

    def __init__(self, rated):
        self.seen = {film["imdb"] for film, _ in rated}
        self.total, self.count, self.loved = collections.Counter(), collections.Counter(), collections.Counter()
        for film, rating in rated:
            weight = WEIGHT.get(rating, SAVED)
            for key in features(film):
                self.total[key] += weight
                self.count[key] += 1
            if rating and rating >= 8:
                for name in film["directors"]:
                    self.loved[name] += WEIGHT[rating]

    def affinity(self, film):
        values = collections.defaultdict(list)
        for key in features(film):
            if self.count[key]:
                smoothing = 1 if key[0] == "directors" else 4
                values[key[0]].append(self.total[key] / (self.count[key] + smoothing))
        return sum(MULTIPLY[kind] * sum(v) / max(len(v), 3 if kind == "keywords" else 1)
                   for kind, v in values.items())

    def loved_by(self, rated, field, minimum=2):
        """Names in at least `minimum` films the user rated four stars or more."""
        counts = collections.Counter(name for film, rating in rated if rating and rating >= 8
                                     for name in film.get(field, []))
        return {name for name, count in counts.items() if count >= minimum}

    def favourites(self):
        return [name for name, _ in self.loved.most_common() if self.total[("directors", name)] > 0]

    def ranked(self, listed):
        """listed is (film, venue). Unseen films that score above zero, best first."""
        found = {}
        for film, venue in listed:
            if film["imdb"] not in self.seen and self.affinity(film) > 0:
                found.setdefault(film["imdb"], (film, []))[1].append(venue)
        best = sorted(found.values(), key=lambda pair: -self.affinity(pair[0]))
        return [{**film, "name": f"{film['name']} · {', '.join(dict.fromkeys(where))}"} for film, where in best]

def api(path, **query):
    query["api_key"] = os.environ["TMDB_API_KEY"]
    url = f"https://api.themoviedb.org/3{path}?{urllib.parse.urlencode(query)}"
    return json.loads(web.read(url))

def only_match(title, year, results):
    """The TMDB id, only when exactly one film fits. Two same-named films means skip."""
    ids = [r["id"] for r in results
           if r.get("release_date") and abs(int(r["release_date"][:4]) - year) <= 1
           and venues.key(r["title"]) == venues.key(title)]
    return ids[0] if len(ids) == 1 else None

def directed(crew, today):
    """Ids of released, reasonably well rated films this person directed, best first."""
    films = [c for c in crew if c["job"] == "Director" and c.get("vote_count", 0) >= 50
             and c.get("vote_average", 0) >= 6.8 and "" < c.get("release_date", "") <= today]
    return [c["id"] for c in sorted(films, key=lambda c: -c["vote_average"])]

def pick(title, year, director, results, directors_of):
    """The TMDB id for a listing. A year or a director has to settle it, or nothing is returned."""
    if year:
        found = only_match(title, year, results)
        if found:
            return found
    if not director:
        return None
    ids = [r["id"] for r in results if venues.key(r["title"]) == venues.key(title)
           and (not year or abs(int((r.get("release_date") or "0")[:4]) - year) <= 1)]
    fits = [i for i in ids[:5] if venues.key(director) in map(venues.key, directors_of(i))]
    return fits[0] if len(fits) == 1 else None

def credited(tmdb_id):
    return [c["name"] for c in api(f"/movie/{tmdb_id}/credits")["crew"] if c["job"] == "Director"]

def search(title, year, director=None):
    return pick(title, year, director, api("/search/movie", query=title)["results"], credited)

def filmography(name, today):
    people = api("/search/person", query=name)["results"]
    if not people:
        return []
    return directed(api(f"/person/{people[0]['id']}/movie_credits")["crew"], today)
