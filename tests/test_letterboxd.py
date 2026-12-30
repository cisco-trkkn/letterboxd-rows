import unittest
import letterboxd

PAGE1 = '<div data-item-slug="rewind-play"></div><a class="next" href="/u/watchlist/page/2/">'
PAGE2 = '<div data-item-slug="chronovisor"></div>'
FILM = ('<body data-tmdb-type="movie" data-tmdb-id="928004">'
        '<a href="http://www.imdb.com/title/tt17555566/maindetails">')

class LetterboxdTest(unittest.TestCase):
    def test_follows_pages_in_order(self):
        pages = {"/u/watchlist/": PAGE1, "/u/watchlist/page/2/": PAGE2}
        self.assertEqual(letterboxd.watchlist("u", pages.__getitem__), ["rewind-play", "chronovisor"])

    def test_failed_page_raises(self):
        pages = {"/u/watchlist/": PAGE1}
        with self.assertRaises(KeyError):
            letterboxd.watchlist("u", pages.__getitem__)

    def test_empty_first_page_raises(self):
        with self.assertRaises(ValueError):
            letterboxd.watchlist("u", lambda path: "<html></html>")

    def test_page_without_tmdb_data_raises(self):
        for page in ("<html></html>", '<body data-tmdb-type="movie">', '<body data-tmdb-id="1">'):
            with self.assertRaises(ValueError):
                letterboxd.film_ids("x", lambda path: page)

    def test_film_ids(self):
        self.assertEqual(letterboxd.film_ids("x", lambda path: FILM),
                         {"tmdb_type": "movie", "tmdb_id": "928004", "imdb": "tt17555566"})
