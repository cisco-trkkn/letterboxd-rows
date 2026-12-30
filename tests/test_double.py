import json, pathlib, unittest
import double

def film(imdb, year=2000, directors=("X",), cast=(), shot=(), runtime=100):
    return {"imdb": imdb, "name": imdb, "year": year, "directors": list(directors), "cast": list(cast),
            "cinematographers": list(shot), "runtime": runtime, "votes": 500, "poster": "p", "countries": []}

class DoubleTest(unittest.TestCase):
    def test_pairs_need_a_shared_credit_and_different_directors(self):
        a, b, c = film("a", shot=["S"]), film("b", 1980, ["Y"], shot=["S"]), film("c", shot=["S"])
        self.assertEqual([(x["imdb"], y["imdb"]) for _, x, y in double.from_credits([a, c], [b])][0][0], "b")
        self.assertEqual(double.from_credits([a, c], []), [])
        self.assertEqual(double.from_credits([], [a, b]), [])

    def test_written_bills_drop_missing_or_fully_seen(self):
        entries = [{"films": [["a", 1, "X"], ["b", 2, "Y"]], "note": "N"}]
        find = lambda title, year, director: film(title)
        self.assertEqual(len(double.written(find, {"a"}, entries)), 1)
        self.assertEqual(double.written(find, {"a", "b"}, entries), [])
        self.assertEqual(double.written(lambda *a: None, set(), entries), [])

    def test_tonight_never_repeats_a_film(self):
        bill = ("N", film("a"), film("b"))
        row = double.tonight([bill], [("M", film("b"), film("c")), ("M", film("d"), film("e"))], [film("a")], 7)
        self.assertEqual([f["name"] for f in row], ["1A. a", "1B. b", "2A. d", "2B. e"])
        self.assertIn("You loved a. Follow it with b (2000): 3h 20m in all.", row[0]["why"])
        self.assertEqual(double.tonight([], [], [], 7), [])

    def test_every_written_bill_is_complete(self):
        for entry in double.WRITTEN:
            self.assertTrue(all(len(f) in (3, 4) for f in entry["films"]) and len(entry["films"]) == 2)
            self.assertTrue(entry["note"])
