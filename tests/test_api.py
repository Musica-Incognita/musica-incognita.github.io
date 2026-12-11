"""Tests de scripts/api.py sur la vraie base (data/db.json) : chaque lien interne de l'API mène à une ressource."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import api  # noqa: E402

DB = ROOT / "data" / "db.json"


@unittest.skipUnless(DB.exists(), "data/db.json absent : lancer build.py")
class TestApi(unittest.TestCase):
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
                    if k in ("api", "charts") and isinstance(v, str):
                        yield v
                    else:
                        yield from refs(v)
            elif isinstance(o, list):
                for v in o:
                    yield from refs(v)
        missing = {r for o in self.files.values() for r in refs(o)} - set(self.files)
        self.assertEqual(missing, set())

    def test_aliases_resolve(self):
        for old, new in self.files["index.json"]["aliases"].items():
            self.assertIn(new, self.files, old)
            self.assertNotIn(old, self.files)

    def test_page_aliases_have_no_resource(self):
        # une ancienne adresse de page (#/classements -> #/ranking) n'est pas une ressource : ignorée, sans erreur
        db = dict(self.db, alias={"#/classements": "#/ranking", "#/a/x-old": "#/a/" + self.db["artists"][0]["id"]})
        aliases = api.build_api(db, "https://example.org")["index.json"]["aliases"]
        self.assertEqual(list(aliases), ["artists/x-old.json"])

    def test_bilingual_names(self):
        for path, o in self.files.items():
            if path.startswith(("subgenres/", "families/")):
                self.assertTrue(o["name"]["fr"] and o["name"]["en"], path)

    def test_artist_fields(self):
        a = self.files["artists/the-beatles.json"]
        self.assertEqual(a["url"], "https://example.org/a/the-beatles/")
        self.assertIn(a["composition"], api.COMPOSITION.values())
        ranked = [x for x in a["albums"] if x["aggregateRank"]]
        self.assertTrue(ranked and all(c.get("position") for x in ranked for c in x["charts"]))


class TestTranslationFallback(unittest.TestCase):
    def test_untranslated_description_falls_back_to_seeds(self):
        # régression : une description de sous-genre non traduite valait null au lieu du texte des seeds
        empty = {"families": {}, "subgenres": {}, "countries": {}, "charts": {}}
        db = {"families": [{"id": "rock", "name": "Rock", "subs": ["x"]}],
              "subgenres": [{"id": "x", "name": "X", "family": "rock", "era": "", "desc": "Texte des seeds.", "artists": []}],
              "artists": [], "charts": {"lists": [], "albums": []}, "countries": {}, "alias": {}, "stats": {},
              "i18n": {"en": empty}}
        d = api.build_api(db, "https://example.org")["subgenres/x.json"]
        self.assertEqual(d["description"], {"fr": "Texte des seeds.", "en": "Texte des seeds."})
        self.assertEqual(d["name"], {"fr": "X", "en": "X"})


if __name__ == "__main__":
    unittest.main()
