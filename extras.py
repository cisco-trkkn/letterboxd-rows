"""Rows that depend on the day or on who made the film, and the reasons shown with films."""
import datetime

import rows

SEASONS = {  # month: (genres, keywords)
    1: (["Documentary"], ["winter", "snow", "new year"]), 2: (["Romance"], []),
    3: (["Western"], ["road trip"]), 4: (["Comedy"], ["spring"]), 5: (["Family"], ["coming of age"]),
    6: ([], ["summer", "beach", "vacation"]), 7: (["Adventure"], ["summer", "beach"]),
    8: ([], ["summer", "road trip", "heat"]), 9: ([], ["high school", "college", "school"]),
    10: (["Horror"], ["halloween"]), 11: (["Crime"], ["film noir", "neo-noir"]),
    12: ([], ["christmas", "holiday", "new year's eve", "winter", "snow"]),
}

def in_season(films, today):
    genres, keywords = SEASONS[today.month]
    return rows.shuffled([f for f in films if set(genres) & set(f["genres"]) or set(keywords) & set(f["keywords"])],
                         today.isoformat(), "season")

def tonight(films, today):
    """Long ones on Friday and Saturday, classics on Sunday, short ones otherwise."""
    weekday = today.weekday()
    if weekday in (4, 5):
        fits = lambda f: f["runtime"] >= 140
    elif weekday == 6:
        fits = lambda f: f["year"] < 1970
    else:
        fits = lambda f: 0 < f["runtime"] < 100
    return rows.shuffled([f for f in films if fits(f)], today.isoformat(), "tonight")

def country_of_the_week(films, today):
    counts = {}
    for film in films:
        for country in film["countries"]:
            if country not in ("United States", "United States of America"):
                counts.setdefault(country, []).append(film)
    choices = sorted(c for c, found in counts.items() if len(found) >= 5)
    if not choices:
        return []
    country = choices[today.isocalendar()[1] % len(choices)]
    return [{**f, "why": f"This week's country: {country}"} for f in counts[country]]

def reason(film, loved):
    """loved maps directors, cast and cinematographers to the names the user rates highly."""
    for field, sentence in (("directors", "Because you rate {}'s films highly"),
                            ("cast", "With {}, from films you rated highly"),
                            ("cinematographers", "Shot by {}, from films you rated highly")):
        for name in film.get(field, []):
            if name in loved[field]:
                return sentence.format(name)
    return None

def explain(films, loved):
    result = []
    for film in films:
        why = film.get("why") or reason(film, loved)
        result.append({**film, "why": why} if why else film)
    return result

def without_repeats(home, limit=20, first=0):
    """Each film shows in one row. The first few rows choose in order; after them, the
    rows with the fewest candidates choose first, so none is starved."""
    used, kept = set(), {}
    for name, films in home[:first] + sorted(home[first:], key=lambda row: len(row[1])):
        kept[name] = [f for f in films if f["imdb"] not in used][:limit]
        used.update(f["imdb"] for f in kept[name])
    return [(name, kept[name]) for name, _ in home]

def leaving(listed, last_days, today):
    """listed is (film, label). Films whose known last screening is within a week."""
    until = (today + datetime.timedelta(days=7)).isoformat()
    found = {}
    for film, label in listed:
        last = last_days.get(film["imdb"])
        if last and last <= until:
            found.setdefault(film["imdb"], (film, []))[1].append(label)
    return [{**f, "name": f"{f['name']} · {', '.join(dict.fromkeys(labels))}"} for f, labels in found.values()]
