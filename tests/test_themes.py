import unittest
import themes

def film(name, directors=(), countries=("United States",), genres=(), year=1980, votes=500):
    return {"name": name, "directors": list(directors), "countries": list(countries),
            "genres": list(genres), "year": year, "votes": votes}

class ThemesTest(unittest.TestCase):
    def test_each_film_lands_in_one_row(self):
        films = [film("loved", ["A"], ["Japan"]), film("japan", countries=["Japan"], year=1950),
                 film("scary", genres=["Horror"]), film("old", year=1950), film("rare", votes=3),
                 film("abroad", countries=["France"]), film("rest")]
        got = {name: [f["name"] for f in found] for name, found in themes.rows(films, {"A"})}
        self.assertEqual(list(got.values()),
                         [["loved"], ["japan"], ["scary"], ["old"], ["rare"], ["abroad"], ["rest"]])
