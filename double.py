"""Double features: two films by different directors with a real reason to be seen together."""
import json
import pathlib
import zlib

WRITTEN = json.loads((pathlib.Path(__file__).parent / "double.json").read_text())

def written(find, seen, entries=WRITTEN):
    """The hand-written bills, as (note, first, second), leaving out any where both films are seen."""
    found = []
    for entry in entries:
        first, second = (find(*film) for film in entry["films"])
        if first and second and not {first["imdb"], second["imdb"]} <= seen:
            found.append((entry["note"], first, second))
    return found

def links(a, b):
    """What the credits share, as (weight, key, sentence). Keywords are too loose to trust here."""
    gap = abs(a["year"] - b["year"])
    shared = [(2, name, f"Both shot by {name}, for different directors.")
              for name in set(a.get("cinematographers", [])) & set(b.get("cinematographers", []))]
    shared += [(1, name, f"{name} in both" + (f", {gap} years apart." if gap > 1 else "."))
               for name in set(a.get("cast", [])) & set(b.get("cast", []))]
    return sorted(shared, key=lambda link: (-link[0], link[1]))

def suits(film):
    return film["runtime"] >= 60 and film["votes"] >= 100 and film["poster"]

def from_credits(unseen, loved):
    """Bills found in the credits, best first. No film or person is used twice."""
    new = [f for f in {f["imdb"]: f for f in unseen}.values() if suits(f)]
    ids = {f["imdb"] for f in new}
    old = [f for f in {f["imdb"]: f for f in loved}.values() if suits(f) and f["imdb"] not in ids]
    pairs = []
    for n, a in enumerate(new):
        for b in new[n + 1:] + old:
            if set(a["directors"]) & set(b["directors"]) or not 140 <= a["runtime"] + b["runtime"] <= 250:
                continue
            for weight, key, line in links(a, b):
                score = (weight + (b["imdb"] not in ids) + 0.5 * (a["countries"][:1] != b["countries"][:1])
                         + 0.5 * (abs(a["year"] - b["year"]) >= 15))
                tie = zlib.crc32("".join(sorted((a["imdb"], b["imdb"]))).encode()) / 2 ** 32
                pairs.append((score + tie, key, line, a, b))
    chosen, used = [], set()
    for score, key, line, a, b in sorted(pairs, key=lambda pair: (-pair[0], pair[1])):
        if not used & {key, a["imdb"], b["imdb"]}:
            used |= {key, a["imdb"], b["imdb"]}
            chosen.append((line, *sorted((a, b), key=lambda f: f["year"])))
    return chosen

def length(minutes):
    return f"{minutes // 60}h {minutes % 60}m" if minutes % 60 else f"{minutes // 60}h"

def tonight(written, found, loved, day):
    """One written bill and two from the credits, in pairs. Each list runs through before repeating."""
    picked = [written[day % len(written)]] if written else []
    used = {f["imdb"] for bill in picked for f in bill[1:]}
    for step in range(len(found)):
        bill = found[(day * 2 + step) % len(found)]
        if len(picked) < 3 and not used & {bill[1]["imdb"], bill[2]["imdb"]}:
            picked.append(bill)
    favourites = {f["imdb"] for f in loved}
    films = []
    for n, (line, first, second) in enumerate(picked, 1):
        known = [f["name"] for f in (first, second) if f["imdb"] in favourites]
        rest = f" You loved {known[0]}." if len(known) == 1 else ""
        total = length(first["runtime"] + second["runtime"])
        films.append({**first, "name": f"{n}A. {first['name']}",
                      "why": f"{line}{rest} Follow it with {second['name']} ({second['year']}): {total} in all."})
        films.append({**second, "name": f"{n}B. {second['name']}",
                      "why": f"{line}{rest} Watch {first['name']} ({first['year']}) first: {total} in all."})
    return films
