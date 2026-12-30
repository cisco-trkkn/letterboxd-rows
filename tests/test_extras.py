import datetime
import unittest
import extras
import showtimes

TODAY = datetime.date(2026, 12, 30)  # a Wednesday

def film(n, **kw):
    return {"imdb": n, "name": n, "year": 1980, "runtime": 95, "genres": [], "keywords": [], "countries": [],
            "directors": [], "cast": [], "cinematographers": [], **kw}

class ExtrasTest(unittest.TestCase):
    def test_dates_roll_into_next_year(self):
        self.assertEqual(showtimes.in_text("Wed_Dec_30 Fri_Jan_1 February 14", TODAY),
                         ("2026-12-30", "2027-01-01", "2027-02-14"))
        self.assertEqual(showtimes.next_label(("2027-01-01",), "2026-12-30"), "Jan 1")
        self.assertEqual(showtimes.next_label(("2026-12-30",), "2026-12-30"), "today")
        self.assertEqual(showtimes.full(("t", 1, "v")), ("t", 1, "v", None, (), None))
        self.assertEqual(showtimes.full(("t", 1, "v", "d")), ("t", 1, "v", "d", (), None))

    def test_tonight_depends_on_the_day(self):
        films = [film("short"), film("long", runtime=180), film("old", runtime=120, year=1950)]
        names = lambda d: [f["name"] for f in extras.tonight(films, d)]
        self.assertEqual(names(TODAY), ["short"])
        self.assertEqual(names(datetime.date(2027, 1, 1)), ["long"])
        self.assertEqual(names(datetime.date(2027, 1, 3)), ["old"])

    def test_no_film_repeats(self):
        got = extras.without_repeats([("a", [film("1")]), ("b", [film("1"), film("2")])])
        self.assertEqual([[f["name"] for f in found] for _, found in got], [["1"], ["2"]])

    def test_small_rows_choose_first(self):
        got = extras.without_repeats([("big", [film("1"), film("2")]), ("small", [film("1")])])
        self.assertEqual([[f["name"] for f in found] for _, found in got], [["2"], ["1"]])
        got = extras.without_repeats([("big", [film("1"), film("2")]), ("small", [film("1")])], first=1)
        self.assertEqual([[f["name"] for f in found] for _, found in got], [["1", "2"], []])

    def test_reason_and_leaving(self):
        loved = {"directors": {"Kurosawa"}, "cast": set(), "cinematographers": set()}
        self.assertIn("Kurosawa", extras.reason(film("r", directors=["Kurosawa"]), loved))
        self.assertIsNone(extras.reason(film("x"), loved))
        listed = [(film("soon"), "Paris Theater"), (film("later"), "Paris Theater")]
        got = extras.leaving(listed, {"soon": "2027-01-02", "later": "2027-03-01"}, TODAY)
        self.assertEqual([f["name"] for f in got], ["soon · Paris Theater"])
