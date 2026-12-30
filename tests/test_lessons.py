import datetime
import unittest
import lessons

LESSON = {"title": "T", "idea": "Why?", "films": [["A", 1950, "X", "Look."], ["Gone", 1960, "Y", "-"],
                                                 ["B", 1970, "Z", "Listen."], ["C", 1980, "W", "Wait."]]}

class LessonsTest(unittest.TestCase):
    def test_films_keep_their_order_and_number_past_gaps(self):
        got = lessons.all_of(lambda t, y, d, i: None if t == "Gone" else {"name": t}, [LESSON])["T"]
        self.assertEqual([f["name"] for f in got], ["1. A", "2. B", "3. C"])
        self.assertEqual(got[1]["why"], "T: Why? Film 2 of 3. Listen.")

    def test_changes_on_monday(self):
        built = {str(n): [n] for n in range(5)}
        week = lambda d: lessons.this_week(built, datetime.date(2027, 1, d))
        self.assertEqual(week(4), week(10))
        self.assertNotEqual(week(10), week(11))

    def test_every_lesson_is_complete(self):
        for lesson in lessons.LESSONS:
            self.assertGreaterEqual(len(lesson["films"]), 3, lesson["title"])
            for film in lesson["films"]:
                self.assertTrue(len(film) in (4, 5) and all(film), film)
