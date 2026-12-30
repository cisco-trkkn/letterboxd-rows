import unittest
import taste

def film(n, directors=(), **kw):
    return {"imdb": f"tt{n}", "name": str(n), "year": 1975, "directors": list(directors), "keywords": [],
            "genres": [], "countries": [], "score": 7.0, "votes": 500, "poster": None, **kw}

class TasteTest(unittest.TestCase):
    def setUp(self):
        self.profile = taste.Profile([(film(1, ["Good"]), 10), (film(2, ["Bad"]), 1), (film(3, ["Saved"]), None)])

    def test_liked_directors_rank_first(self):
        score = lambda d: self.profile.affinity(film(9, [d]))
        self.assertGreater(score("Good"), score("Saved"))
        self.assertGreater(score("Saved"), score("Nobody"))
        self.assertGreater(score("Nobody"), score("Bad"))

    def test_favourites_are_from_high_ratings_only(self):
        self.assertEqual(self.profile.favourites(), ["Good"])

    def test_might_like_needs_a_liked_director(self):
        found = self.profile.might_like([(film(5, ["Good"]), "A"), (film(6, ["Nobody"]), "B"), (film(1, ["Good"]), "A")])
        self.assertEqual([f["name"] for f in found], ["5 · A"])

    def test_same_title_and_year_twice_is_skipped(self):
        results = [{"id": 1, "title": "Black Rain", "release_date": "1989-01-01"},
                   {"id": 2, "title": "Black Rain", "release_date": "1989-05-01"}]
        self.assertIsNone(taste.only_match("Black Rain", 1989, results))
        self.assertEqual(taste.only_match("Black Rain", 1989, results[:1]), 1)

    def test_filmography_keeps_directed_well_rated_released_films(self):
        crew = [{"id": 1, "job": "Director", "vote_count": 500, "vote_average": 7.5, "release_date": "1970-01-01"},
                {"id": 2, "job": "Editor", "vote_count": 500, "vote_average": 7.5, "release_date": "1970-01-01"},
                {"id": 3, "job": "Director", "vote_count": 5, "vote_average": 9.0, "release_date": "1970-01-01"},
                {"id": 4, "job": "Director", "vote_count": 500, "vote_average": 7.5, "release_date": "2030-01-01"}]
        self.assertEqual(taste.directed(crew, "2026-12-30"), [1])
