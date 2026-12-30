import unittest
import rows

def make(n, **kw):
    base = {"imdb": f"tt{n}", "name": str(n), "year": 1975, "runtime": 90, "genres": [],
            "countries": [], "directors": [], "keywords": [], "score": 5.0, "votes": 500, "poster": None}
    return {**base, **kw}

def ids(films):
    return [f["imdb"] for f in films]

class RowsTest(unittest.TestCase):
    def test_home_rules(self):
        films = [make(1, score=9.0, votes=10), make(2, score=8.0, runtime=100, genres=["Thriller"]),
                 make(3, runtime=0, genres=["Comedy"]), make(4, runtime=89)]
        home = dict(rows.home(films, "2026-01-01"))
        self.assertEqual(len(home), 9)
        self.assertEqual(ids(home["Recently added"]), ["tt1", "tt2", "tt3", "tt4"])
        self.assertEqual(ids(home["Highest rated"]), ["tt2", "tt3", "tt4"])
        self.assertEqual(ids(home["Under 90 Minutes"]), ["tt4"])
        self.assertEqual(ids(home["Tense"]), ["tt2"])
        self.assertEqual(ids(home["Light and fun"]), ["tt3"])

    def test_dropdowns(self):
        films = [make(1, directors=["A"]), make(2, directors=["A", "B"], year=0)]
        drop = rows.dropdowns(films, "2026-01-01")
        self.assertEqual(sorted(drop), ["Actor", "Cinematographer", "Country", "Decade", "Director", "Genre", "Length", "Mood"])
        self.assertEqual(list(drop["Director"]), ["A"])
        self.assertEqual(list(drop["Decade"]), ["1970s"])

    def test_shuffle_is_daily(self):
        films = [make(n, genres=["Horror"]) for n in range(30)]
        day = lambda d: ids(dict(rows.home(films, d))["Horror"])
        self.assertEqual(day("2026-01-01"), day("2026-01-01"))
        self.assertNotEqual(day("2026-01-01"), day("2026-01-02"))
