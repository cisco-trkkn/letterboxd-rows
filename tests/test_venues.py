import unittest
import venues

METRO = ('<h3 class="movie_title"><a href="x">Blade Runner: The Final Cut</a></h3><div></div>'
         '<h5> Director: Ridley Scott</h5><h5>1982 / 117min / DCP</h5>'
         '<h3 class="movie_title"><a href="y">A Shorts Night</a></h3><p></p>')
IFC_HOME = ('<a href="https://www.ifccenter.com/films/daisies/">x</a>'
            '<a href="https://www.ifccenter.com/films/daisies/">y</a>')
IFC_FILM = '<h1 class="title">Daisies</h1><li><strong>Year</strong> 1966</li>'
RSS = ('<item><link>https://letterboxd.com/u/film/heat-1995/</link><letterboxd:memberRating>4.5</letterboxd:memberRating></item>'
       '<item><link>https://letterboxd.com/u/film/ran/1/</link></item>')

def film(name, year, imdb):
    return {"name": name, "year": year, "imdb": imdb, "poster": None}

class VenuesTest(unittest.TestCase):
    def test_metrograph(self):
        self.assertEqual(venues.metrograph(lambda url: METRO),
                         [("Blade Runner: The Final Cut", 1982, "Metrograph"),
                          ("A Shorts Night", 0, "Metrograph")])

    def test_ifc_reads_each_film_once(self):
        pages = {"https://www.ifccenter.com/": IFC_HOME,
                 "https://www.ifccenter.com/films/daisies/": IFC_FILM}
        self.assertEqual(venues.ifc(pages.__getitem__), [("Daisies", 1966, "IFC Center")])

    def test_matches_on_title_and_year(self):
        films = [film("Blade Runner", 1982, "tt1"), film("Daisies", 1990, "tt2"), film("Chronovisor", 2026, "tt3")]
        listings = [("Blade Runner: The Final Cut", 1982, "Metrograph"), ("Blade Runner", 1982, "IFC Center"),
                    ("Daisies", 1966, "IFC Center"), ("Chronovisor", 0, "Metrograph")]
        found = venues.playing(listings, films + films[:1])
        self.assertEqual([(f["imdb"], f["name"]) for f in found],
                         [("tt1", "Blade Runner · Metrograph, IFC Center")])

    def test_recorded_listings_expire(self):
        saved = [{"title": "A", "year": 1, "venue": "V", "until": "2027-01-01"},
                 {"title": "B", "year": 2, "venue": "V", "until": "2026-12-30"}]
        self.assertEqual(venues.recorded(saved, "2027-01-01"), [("A", 1, "V")])

    def test_diary_slugs(self):
        self.assertEqual(venues.diary("u", lambda url: RSS), {"heat-1995": 9, "ran": 0})
