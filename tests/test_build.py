import unittest
import urllib.error
import build

IDS = {"tmdb_type": "movie", "tmdb_id": "5", "imdb": "tt1"}

def look(tmdb_id, imdb):
    return {"imdb": imdb, "name": "A"}

class BuildTest(unittest.TestCase):
    def test_caches_and_reports_unmatched(self):
        calls = []
        def ids(slug):
            calls.append(slug)
            return IDS if slug == "a" else {"tmdb_type": "tv", "tmdb_id": "1", "imdb": None}
        cache = {}
        films, unmatched = build.collect(["a", "b"], cache, 1000, ids, look)
        self.assertEqual(([f["imdb"] for f in films], unmatched), (["tt1"], ["b"]))
        build.collect(["a"], cache, 1001, ids, look)
        self.assertEqual(calls, ["a", "b"])
        build.collect(["a"], cache, 1031, ids, look)
        self.assertEqual(calls, ["a", "b", "a"])

    def test_404_skips_film_without_caching(self):
        def gone(*args):
            raise urllib.error.HTTPError("u", 404, "Not Found", None, None)
        for ids, find in ((gone, look), (lambda slug: IDS, gone)):
            cache = {}
            self.assertEqual(build.collect(["a"], cache, 1000, ids, find), ([], ["a"]))
            self.assertEqual(cache, {})

    def test_other_http_errors_abort(self):
        def down(*args):
            raise urllib.error.HTTPError("u", 500, "Server Error", None, None)
        with self.assertRaises(urllib.error.HTTPError):
            build.collect(["a"], {}, 1000, lambda slug: IDS, down)

    def test_picks_skip_watchlist_films_and_cache(self):
        calls = []
        def film(tmdb_id, imdb):
            calls.append(tmdb_id)
            return {"imdb": f"tt{tmdb_id}", "name": "A"}
        cache = {}
        listed = [{"imdb": "tt2"}]
        found = build.picks([{"tmdb_id": 1}, {"tmdb_id": 2}], cache, 1000, listed, film)
        self.assertEqual([f["imdb"] for f in found], ["tt1"])
        build.picks([{"tmdb_id": 1}], cache, 1001, listed, film)
        self.assertEqual(calls, [1, 2])

    def test_partial_read_rejected(self):
        with self.assertRaises(SystemExit):
            build.check_count(4, 10)
        build.check_count(5, 10)
