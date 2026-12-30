import unittest
import repertory
import taste

class RepertoryTest(unittest.TestCase):
    def test_titles_and_directors_are_tidied(self):
        self.assertEqual(repertory.one("Roxy", "Belly - 35MM", "1998"), ("Belly", 1998, "Roxy", None))
        self.assertEqual(repertory.one("Film Forum", "Ernst Lubitsch’s TROUBLE IN PARADISE in 35mm", None, "Ernst Lubitsch"),
                         ("TROUBLE IN PARADISE", None, "Film Forum", "Ernst Lubitsch"))
        self.assertEqual(repertory.one("Spectacle", "EC: SUNRISE", None, "Dir. F.W. Murnau"),
                         ("SUNRISE", None, "Spectacle", "F.W. Murnau"))

    def test_japan_society_series(self):
        page = ('<h4 class="simple-grid__item__title"> LADY SNOWBLOOD </h4> <div>Friday</div>'
                '<em>Dir. Toshiya Fujita, 1973, 96 min.</em>')
        self.assertEqual(repertory.japan_series(page), [("LADY SNOWBLOOD", 1973, "Japan Society", "Toshiya Fujita")])

    def test_paris_drops_closed_films(self):
        page = ('"FilmName":"Ran","Director":"Akira Kurosawa","ClosingDate":"2027-01-30"'
                '"FilmName":"Old","Director":"Someone","ClosingDate":"2026-01-01"')
        self.assertEqual([x[:4] for x in repertory.paris_films(page, "2026-12-30")], [("Ran", None, "Paris Theater", "Akira Kurosawa")])

    def test_anthology_listing(self):
        page = ('<ul><li>\nKazuo Hara<br />\n<a href="/film_screenings/calendar?view=list#showing-1">'
                'EXTREME PRIVATE EROS: LOVE SONG 1974</a><br />February 15</li></ul>')
        self.assertEqual([x[:4] for x in repertory.anthology_listing(page)],
                         [("EXTREME PRIVATE EROS: LOVE SONG", 1974, "Anthology", "Kazuo Hara")])

    def test_director_settles_films_without_a_year(self):
        results = [{"id": 1, "title": "Sunrise", "release_date": "1927-09-23"},
                   {"id": 2, "title": "Sunrise", "release_date": "2024-01-01"}]
        directors = {1: ["F.W. Murnau"], 2: ["Andrew Baird"]}
        self.assertEqual(taste.pick("SUNRISE", None, "F. W. Murnau", results, directors.get), 1)
        self.assertIsNone(taste.pick("SUNRISE", None, None, results, directors.get))
        self.assertIsNone(taste.pick("SUNRISE", None, "Nobody", results, directors.get))

    def test_new_films_are_hidden_unless_saved(self):
        import build
        films = [{"imdb": "a", "year": 2026}, {"imdb": "b", "year": 2026}, {"imdb": "c", "year": 1975}]
        self.assertEqual([f["imdb"] for f in build.older(films, {"b"})], ["b", "c"])
