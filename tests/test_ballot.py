import json
import pathlib
import tempfile
import unittest
import ballot

def film(n, **kw):
    return {"imdb": n, "name": n, "year": 1980, "runtime": 100, "votes": 500, "genres": ["Drama"], "countries": [],
            "keywords": [], "directors": [n], "poster": "p", **kw}

class BallotTest(unittest.TestCase):
    def test_five_varied_films_of_party_length(self):
        films = [film(str(n), year=1930 + 10 * n, genres=[str(n)]) for n in range(8)]
        films += [film("long", runtime=200), film("obscure", votes=3)]
        five = ballot.tonight(films, {"1", "2"}, "2026-12-30")
        names = {f["name"] for f in five}
        self.assertEqual(len(names), 5)
        self.assertLessEqual({"1", "2"}, names)
        self.assertFalse({"long", "obscure"} & names)
        self.assertEqual(five, ballot.tonight(films, {"1", "2"}, "2026-12-30"))

    def test_page_gets_the_same_five(self):
        with tempfile.TemporaryDirectory() as folder:
            out = pathlib.Path(folder)
            web = pathlib.Path(ballot.__file__).parent / "web"
            ballot.write(web, out, [film("a")], [film("a"), film("b"), film("no poster", poster=None)], {"b"}, "d")
            data = json.loads((out / "ballot/films.json").read_text())
            self.assertTrue((out / "ballot/index.html").exists())
        self.assertEqual(data["tonight"], ["a"])
        self.assertEqual([(f["id"], f["shared"]) for f in data["films"]], [("a", False), ("b", True)])
