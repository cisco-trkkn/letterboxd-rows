"""Tonight's Ballot: five varied films for the TV row, and the pool the phone page deals from."""
import json
import shutil

import rows

def spread(films, count=5):
    """Takes films in order, first avoiding a repeated director, decade or main genre, then relaxing."""
    chosen = []
    for strict in (3, 1, 0):
        for film in films:
            if len(chosen) == count:
                return chosen
            if film in chosen:
                continue
            clash = any((strict and set(film["directors"]) & set(c["directors"]))
                        or (strict == 3 and film["year"] // 10 == c["year"] // 10)
                        or (strict == 3 and film["genres"][:1] == c["genres"][:1]) for c in chosen)
            if not clash:
                chosen.append(film)
    return chosen

def tonight(films, shared, day):
    """Watch-party length, and known well enough to be findable. Up to three that a friend wants too."""
    fits = [f for f in rows.shuffled(films, day, "ballot") if 70 <= f["runtime"] <= 135 and f["votes"] >= 150]
    wanted = spread([f for f in fits if f["imdb"] in shared], 3)
    return spread(wanted + [f for f in fits if f not in wanted])

def entry(film, shared):
    return {"id": film["imdb"], "name": film["name"], "year": film["year"], "runtime": film["runtime"],
            "genres": film["genres"], "countries": film["countries"], "directors": film["directors"],
            "moods": rows.moods_of(film), "votes": film["votes"], "poster": film["poster"],
            "shared": film["imdb"] in shared}

def write(web, out, five, pool, shared, day):
    shutil.copytree(web, out, dirs_exist_ok=True)
    films = {f["imdb"]: entry(f, shared) for f in five + pool if f["runtime"] and f["poster"]}
    (out / "ballot" / "films.json").write_text(json.dumps(
        {"day": day, "tonight": [f["imdb"] for f in five if f["imdb"] in films], "films": list(films.values())},
        ensure_ascii=False))
