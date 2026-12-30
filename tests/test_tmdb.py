import io
import unittest
from unittest import mock
import tmdb

RAW = {"imdb_id": "tt1", "title": "A", "release_date": "1999-01-02", "runtime": 90,
       "genres": [{"name": "Horror"}], "production_countries": [{"name": "Japan"}],
       "credits": {"crew": [{"job": "Director", "name": "D"}, {"job": "Editor", "name": "E"}]},
       "keywords": {"keywords": [{"name": "ghost"}]},
       "vote_average": 7.5, "vote_count": 300, "poster_path": "/p.jpg", "backdrop_path": "/b.jpg", "overview": "Plot."}

class TmdbTest(unittest.TestCase):
    def test_identifies_itself(self):
        with mock.patch.dict("os.environ", {"TMDB_API_KEY": "k"}), \
             mock.patch("urllib.request.urlopen", return_value=io.BytesIO(b"{}")) as urlopen:
            tmdb.fetch("5")
        self.assertEqual(urlopen.call_args.args[0].get_header("User-agent"), "letterboxd-rows/1.0")

    def test_shapes_film(self):
        self.assertEqual(tmdb.film("5", None, lambda i: RAW), {
            "imdb": "tt1", "name": "A", "year": 1999, "runtime": 90, "genres": ["Horror"],
            "countries": ["Japan"], "directors": ["D"], "cast": [], "cinematographers": [], "keywords": ["ghost"],
            "score": 7.5, "votes": 300, "overview": "Plot.", "backdrop": "/b.jpg", "poster": "https://image.tmdb.org/t/p/w500/p.jpg"})

    def test_missing_fields_and_imdb_fallback(self):
        film = tmdb.film("5", "tt9", lambda i: {"title": "B"})
        self.assertEqual((film["imdb"], film["year"], film["runtime"], film["poster"]),
                         ("tt9", 0, 0, None))
