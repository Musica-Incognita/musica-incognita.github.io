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
class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = json.loads(DB.read_text(encoding="utf-8"))
        cls.files = api.build_api(cls.db, "https://example.org")

    def test_un_fichier_par_ressource(self):
        n = len(self.db["artists"]) + len(self.db["subgenres"]) + len(self.db["families"]) + 2
        self.assertEqual(len(self.files), n)
        self.assertEqual(self.files["index.json"]["version"], api.VERSION)

    def test_liens_resolus(self):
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

    def test_anciennes_ressources_resolues(self):
        for old, new in self.files["index.json"]["aliases"].items():
            self.assertIn(new, self.files, old)
            self.assertNotIn(old, self.files)

    def test_ancienne_adresse_de_page_sans_ressource(self):
        # une ancienne adresse de page (#/classements -> #/ranking) n'est pas une ressource : ignorée, sans erreur
        db = dict(self.db, alias={"#/classements": "#/ranking", "#/a/x-old": "#/a/" + self.db["artists"][0]["id"]})
        aliases = api.build_api(db, "https://example.org")["index.json"]["aliases"]
        self.assertEqual(list(aliases), ["artists/x-old.json"])

    def test_noms_dans_chaque_langue(self):
        for path, o in self.files.items():
            if path.startswith(("subgenres/", "families/")):
                self.assertTrue(o["name"]["fr"] and o["name"]["en"], path)

    def test_champs_d_artiste(self):
        a = self.files["artists/the-beatles.json"]
        self.assertEqual(a["url"], "https://example.org/a/the-beatles/")
        self.assertIn(a["composition"], api.COMPOSITION.values())
        ranked = [x for x in a["albums"] if x["aggregateRank"]]
        self.assertTrue(ranked and all(c.get("position") for x in ranked for c in x["charts"]))


class RepliTraduction(unittest.TestCase):
    def test_description_non_traduite_reprend_les_seeds(self):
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
