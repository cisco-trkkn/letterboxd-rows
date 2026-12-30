"""Short programmes: one idea, a few films in order, and what to look for in each."""
import json
import pathlib

LESSONS = json.loads((pathlib.Path(__file__).parent / "lessons.json").read_text())

def programme(lesson, find):
    """find(title, year, director, tmdb_id) returns a film or None. Missing films are left out.
    An entry may end with a TMDB id, for titles a search cannot settle."""
    films = [(find(title, year, director, rest[0] if rest else None), note)
             for title, year, director, note, *rest in lesson["films"]]
    films = [(film, note) for film, note in films if film]
    return [{**film, "name": f"{n}. {film['name']}",
             "why": f"{lesson['title']}: {lesson['idea']} Film {n} of {len(films)}. {note}"}
            for n, (film, note) in enumerate(films, 1)]

def all_of(find, lessons=LESSONS):
    built = {lesson["title"]: programme(lesson, find) for lesson in lessons}
    return {title: films for title, films in built.items() if len(films) >= 3}

def this_week(built, today):
    """A new lesson every Monday."""
    titles = list(built)
    return built[titles[(today.toordinal() - 1) // 7 % len(titles)]] if titles else []
