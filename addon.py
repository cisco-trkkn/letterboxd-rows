"""Writes the static Stremio add-on files."""
import json
import re

# The rest live in Nuvio folders, which ignore showInHome.
ON_HOME = {"This Week's Lesson", "Tonight's Ballot"}

def slug(text):
    return re.sub(r"[^a-z0-9 -]", "", text.lower()).replace(" ", "-")

def metas(films):
    return {"metas": [{"id": f["imdb"], "type": "movie", "name": f["name"], "poster": f["poster"],
                       **({"description": f["why"]} if f.get("why") else {})} for f in films]}

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False))

def write(out, home, dropdowns):
    catalogs = []
    for label, films in home:
        catalogs.append({"type": "movie", "id": slug(label), "name": label,
                         "showInHome": label in ON_HOME})
        save(out / "catalog/movie" / f"{slug(label)}.json", metas(films))
    for label, groups in dropdowns.items():
        if not groups:
            continue
        ident = f"by-{slug(label)}"
        options = {value.replace("/", "-"): films for value, films in groups.items()}
        catalogs.append({"type": "movie", "id": ident, "name": f"By {label.lower()}",
                         "extra": [{"name": "genre", "isRequired": True, "options": list(options)}]})
        for value, films in options.items():
            save(out / "catalog/movie" / ident / f"genre={value}.json", metas(films))
    save(out / "manifest.json", {
        "id": "local.letterboxd-rows", "version": "1.8.0", "name": "My Watchlist",
        "description": "Letterboxd watchlist in rows", "resources": ["catalog"],
        "types": ["movie"], "idPrefixes": ["tt"], "catalogs": catalogs})
