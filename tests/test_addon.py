import json, pathlib, tempfile, unittest
import addon

FILM = {"imdb": "tt1", "name": "A", "poster": None}

class AddonTest(unittest.TestCase):
    def test_writes_manifest_and_catalogs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            addon.write(out, [("Recently added", [FILM])], {"Genre": {"Science Fiction": [FILM]}})
            manifest = json.loads((out / "manifest.json").read_text())
            first, second = manifest["catalogs"]
            self.assertNotIn("extra", first)
            self.assertEqual(second["extra"], [{"name": "genre", "isRequired": True, "options": ["Science Fiction"]}])
            for path in ("catalog/movie/recently-added.json", "catalog/movie/by-genre/genre=Science Fiction.json"):
                self.assertEqual(json.loads((out / path).read_text())["metas"][0]["id"], "tt1")

    def test_only_the_changing_rows_show_on_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            addon.write(out, [("Tonight's Ballot", [FILM]), ("Comedy", [FILM])], {})
            catalogs = json.loads((out / "manifest.json").read_text())["catalogs"]
            self.assertEqual([c["showInHome"] for c in catalogs], [True, False])

    def test_our_note_comes_before_the_plot(self):
        meta = addon.meta({**FILM, "why": "Why.", "overview": "Plot.", "year": 1999, "backdrop": "/b.jpg"})
        self.assertEqual(meta["description"], "Why. Plot.")
        self.assertTrue(meta["background"].endswith("/b.jpg"))
