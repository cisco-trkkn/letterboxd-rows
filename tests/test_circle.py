import contextlib
import io
import unittest
import circle

class CircleTest(unittest.TestCase):
    def test_rows_compare_the_two_people(self):
        people = [{"watchlist": ["both", "i-loved", "i-hated", "new"], "ratings": {"they-loved": 9, "meh": 5, "i-loved": 8}}]
        got = circle.slugs(people, ["both", "mine"], {"i-loved": 9, "i-hated": 2})
        self.assertEqual(list(got.values()), [["both"], ["they-loved"], ["i-loved"], ["new"]])

    def test_ratings_build_up_and_names_stay_private(self):
        store = {"secretname": {"ratings": {"old": 8}, "watchlist": ["a"], "day": 100}}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            circle.refresh(store, 101, ["secretname"], lambda n: self.fail("too soon"), lambda n: {"new": 10, "unrated": 0})
        self.assertEqual(store["secretname"]["ratings"], {"old": 8, "new": 10})
        self.assertNotIn("secretname", out.getvalue())

    def test_a_blocked_page_keeps_what_was_known(self):
        def refuse(name):
            raise OSError("https://letterboxd.com/secretname")
        store = {"secretname": {"ratings": {"old": 8}, "watchlist": ["a"], "day": 0}}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(circle.refresh(store, 50, ["secretname"], refuse, refuse)[0]["watchlist"], ["a"])

    def test_borrowed_films_follow_the_users_taste(self):
        found = {name: [] for name in circle.ROWS}
        found[circle.ROWS[3]] = ["low", "high", "bad", "missing"]
        films = {"low": {"n": 1}, "high": {"n": 5}, "bad": {"n": -1}}
        got = dict(circle.build(found, films.get, lambda f: f["n"]))
        self.assertEqual([f["n"] for f in got[circle.ROWS[3]]], [5, 1])
