"""Sorts unseen films playing in New York into rows. Each film lands in the first row it fits."""

def rows(films, loved, limit=20):
    """films are best first; loved is the set of the user's favourite directors."""
    themes = [
        ("From Directors You Love", lambda f: loved & set(f["directors"])),
        ("Japan in New York", lambda f: "Japan" in f["countries"]),
        ("After Midnight", lambda f: {"Horror", "Thriller"} & set(f["genres"])),
        ("The Old Masters", lambda f: f["year"] < 1970),
        ("Deep Cuts", lambda f: f["votes"] < 100),
        ("Passport Required", lambda f: f["countries"] and
            not {"United States", "United States of America", "United Kingdom"} & set(f["countries"])),
        ("Also on the Marquee", lambda f: True),
    ]
    grouped = {name: [] for name, _ in themes}
    for film in films:
        name = next(name for name, fits in themes if fits(film))
        grouped[name].append(film)
    return [(name, found[:limit]) for name, found in grouped.items()]
