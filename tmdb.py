"""Looks a film up on The Movie Database."""
import json
import os

import web

def fetch(tmdb_id):
    url = (f"https://api.themoviedb.org/3/movie/{tmdb_id}"
           f"?api_key={os.environ['TMDB_API_KEY']}&append_to_response=keywords,credits")
    return json.loads(web.read(url))

def film(tmdb_id, imdb, get=fetch):
    raw = get(tmdb_id)
    poster = raw.get("poster_path")
    return {
        "imdb": raw.get("imdb_id") or imdb,
        "name": raw["title"],
        "year": int((raw.get("release_date") or "0")[:4]),
        "runtime": raw.get("runtime") or 0,
        "genres": [g["name"] for g in raw.get("genres", [])],
        "countries": [c["name"] for c in raw.get("production_countries", [])],
        "directors": [c["name"] for c in raw.get("credits", {}).get("crew", []) if c["job"] == "Director"],
        "cast": [c["name"] for c in raw.get("credits", {}).get("cast", [])[:5]],
        "cinematographers": [c["name"] for c in raw.get("credits", {}).get("crew", [])
                             if c["job"] == "Director of Photography"],
        "keywords": [k["name"] for k in raw.get("keywords", {}).get("keywords", [])],
        "score": raw.get("vote_average") or 0,
        "votes": raw.get("vote_count") or 0,
        "poster": f"https://image.tmdb.org/t/p/w500{poster}" if poster else None,
    }
