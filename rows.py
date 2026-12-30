"""Groups films into rows. Films arrive newest-added first."""
import json
import pathlib
import random

MOODS = json.loads((pathlib.Path(__file__).parent / "moods.json").read_text())

def moods_of(film):
    genres, keywords = set(film["genres"]), set(film["keywords"])
    return [name for name, rule in MOODS.items()
            if (genres & set(rule["genres"]) or keywords & set(rule["keywords"]))
            and not genres & set(rule["not_genres"])]

def lengths_of(film):
    minutes = film["runtime"]
    if not minutes:
        return []
    if minutes < 100:
        return ["Under 100 minutes"]
    return ["100 to 140 minutes"] if minutes <= 140 else ["Over 140 minutes"]

def shuffled(films, day, label):
    films = list(films)
    random.Random(f"{day}:{label}").shuffle(films)
    return films

def home(films, day):
    rated = sorted((f for f in films if f["votes"] >= 200), key=lambda f: -f["score"])
    result = [("Recently added", films[:30]), ("Highest rated", rated[:30])]
    short = [f for f in films if 0 < f["runtime"] < 90]
    result.append(("Under 90 Minutes", shuffled(short, day, "short")))
    for mood in MOODS:
        result.append((mood, shuffled([f for f in films if mood in moods_of(f)], day, mood)))
    for genre in ("Comedy", "Horror"):  # "Tense" already covers thrillers
        result.append((genre, shuffled([f for f in films if genre in f["genres"]], day, genre)))
    return result

def dropdowns(films, day):
    keys = {
        "Genre": lambda f: f["genres"],
        "Mood": moods_of,
        "Length": lengths_of,
        "Decade": lambda f: [f"{f['year'] // 10 * 10}s"] if f["year"] else [],
        "Country": lambda f: f["countries"],
        "Director": lambda f: f["directors"],
        "Actor": lambda f: f.get("cast", []),
        "Cinematographer": lambda f: f.get("cinematographers", []),
    }
    result = {}
    for label, values_of in keys.items():
        groups = {}
        for film in films:
            for value in values_of(film):
                groups.setdefault(value, []).append(film)
        minimum = 2 if label in ("Director", "Actor", "Cinematographer") else 1
        result[label] = {value: shuffled(group, day, value)
                         for value, group in sorted(groups.items()) if len(group) >= minimum}
    return result
