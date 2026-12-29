"""Tests of scripts/api.py on the real database (data/db.json): every internal link of the API leads to a resource."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import api  # noqa: E402

DB = ROOT / "data" / "db.json"


@unittest.skipUnless(DB.exists(), "data/db.json missing: run build.py")
class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = json.loads(DB.read_text(encoding="utf-8"))
        cls.files = api.build_api(cls.db, "https://example.org")

    def test_one_file_per_resource(self):
        n = len(self.db["artists"]) + len(self.db["subgenres"]) + len(self.db["families"]) + 2
        self.assertEqual(len(self.files), n)
        self.assertEqual(self.files["index.json"]["version"], api.VERSION)

    def test_links_resolve(self):
        def refs(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("api", "ranking") and isinstance(v, str):
                        yield v
                    else:
                        yield from refs(v)
            elif isinstance(o, list):
                for v in o:
                    yield from refs(v)
        missing = {r for o in self.files.values() for r in refs(o)} - set(self.files)
        self.assertEqual(missing, set())

    def test_names_in_every_language(self):
        for path, o in self.files.items():
            if path.startswith(("subgenres/", "families/")):
                self.assertTrue(o["name"]["fr"] and o["name"]["en"], path)

    def test_artist_fields(self):
        a = self.files["artists/the-beatles.json"]
        self.assertEqual(a["url"], "https://example.org/artist/the-beatles/")
        self.assertIn(a["composition"], api.COMPOSITION.values())
        self.assertEqual((a["begin"], a["end"]), (1960, 1970))
        ranked = [x for x in a["albums"] if x["rank"]]
        self.assertTrue(ranked and all(c.get("chart") and c.get("position") for x in ranked for c in x["charts"]))
        self.assertTrue(all(x["source"] in ("editorial", "charts") for x in a["albums"]))
        kinds = {x["kind"] for o in self.files.values() for x in o.get("albums", []) if isinstance(x, dict) and "kind" in x}
        self.assertFalse(kinds & {"compil", "BO"})  # English words in the API

    def test_several_countries(self):
        mia = self.files["artists/m-i-a.json"]
        self.assertEqual([c["code"] for c in mia["countries"]], ["GB", "LK"])
        self.assertEqual([c["code"] for c in self.files["artists/the-beatles.json"]["countries"]], ["GB"])

    def test_aggregate_ranking(self):
        r = self.files["ranking.json"]
        self.assertEqual(self.files["index.json"]["ranking"], "ranking.json")
        self.assertTrue(r["charts"] and all(c["id"] and c["name"] for c in r["charts"]))
        self.assertEqual([g["rank"] for g in r["albums"][:3]], [1, 2, 3])


class TranslationFallback(unittest.TestCase):
    def test_untranslated_description_uses_the_seeds(self):
        # regression: an untranslated subgenre description was null instead of the seeds' text
        empty = {"families": {}, "subgenres": {}, "countries": {}, "charts": {}}
        db = {"families": [{"id": "rock", "name": "Rock", "subs": ["x"]}],
              "subgenres": [{"id": "x", "name": "X", "family": "rock", "era": "", "desc": "Texte des seeds.", "artists": []}],
              "artists": [], "charts": {"lists": [], "albums": []}, "countries": {}, "stats": {},
              "i18n": {"en": empty}}
        d = api.build_api(db, "https://example.org")["subgenres/x.json"]
        self.assertEqual(d["description"], {"fr": "Texte des seeds.", "en": "Texte des seeds."})
        self.assertEqual(d["name"], {"fr": "X", "en": "X"})


if __name__ == "__main__":
    unittest.main()
