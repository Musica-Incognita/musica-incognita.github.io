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
                    if k in ("api", "ranking") and isinstance(v, str):
                        yield v
                    else:
                        yield from refs(v)
            elif isinstance(o, list):
                for v in o:
                    yield from refs(v)
        missing = {r for o in self.files.values() for r in refs(o)} - set(self.files)
        self.assertEqual(missing, set())

    def test_noms_dans_chaque_langue(self):
        for path, o in self.files.items():
            if path.startswith(("subgenres/", "families/")):
                self.assertTrue(o["name"]["fr"] and o["name"]["en"], path)

    def test_champs_d_artiste(self):
        a = self.files["artists/the-beatles.json"]
        self.assertEqual(a["url"], "https://example.org/artist/the-beatles/")
        self.assertIn(a["composition"], api.COMPOSITION.values())
        self.assertEqual((a["begin"], a["end"]), (1960, 1970))
        ranked = [x for x in a["albums"] if x["rank"]]
        self.assertTrue(ranked and all(c.get("chart") and c.get("position") for x in ranked for c in x["charts"]))
        self.assertTrue(all(x["source"] in ("editorial", "charts") for x in a["albums"]))
        kinds = {x["kind"] for o in self.files.values() for x in o.get("albums", []) if isinstance(x, dict) and "kind" in x}
        self.assertFalse(kinds & {"compil", "BO"})  # mots anglais dans l'API

    def test_classement_agrege(self):
        r = self.files["ranking.json"]
        self.assertEqual(self.files["index.json"]["ranking"], "ranking.json")
        self.assertTrue(r["charts"] and all(c["id"] and c["name"] for c in r["charts"]))
        self.assertEqual([g["rank"] for g in r["albums"][:3]], [1, 2, 3])


class RepliTraduction(unittest.TestCase):
    def test_description_non_traduite_reprend_les_seeds(self):
        # régression : une description de sous-genre non traduite valait null au lieu du texte des seeds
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
