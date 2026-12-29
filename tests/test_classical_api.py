"""Static API of the classical site (scripts/classical_api.py): every link leads to a file, texts in every language."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import classical  # noqa: E402
import classical_api  # noqa: E402


def walk(x):
    if isinstance(x, dict):
        yield x
        x = list(x.values())
    if isinstance(x, list):
        for y in x:
            yield from walk(y)


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db, cls.i18n = classical.build_db()
        cls.files = classical_api.build_api(cls.db, cls.i18n, "https://x/classical")

    def test_links_and_languages(self):
        for path, obj in self.files.items():
            for d in walk(obj):
                if "api" in d:
                    self.assertIn(d["api"], self.files, path)
                if "fr" in d and "wikipedia.org" not in d["fr"]:  # Wikipedia articles: a language may be missing
                    self.assertEqual(set(d), set(classical.ui_languages()), path)
                    self.assertTrue(all(d.values()), (path, d))

    def test_wikipedia_articles(self):
        w = {p: o["wikipedia"] for p, o in self.files.items() if p.startswith("composers/")}
        self.assertEqual([p for p, d in w.items() if "en" not in d], [])
        self.assertEqual(w["composers/john-adams.json"]["fr"], "https://fr.wikipedia.org/wiki/John_Adams_%28compositeur%29")
        self.assertEqual(set(w["composers/johann-paul-von-westhoff.json"]), {"en", "fr"})

    def test_several_countries(self):
        c = self.files["composers/igor-stravinsky.json"]
        self.assertEqual(c["countries"], ["RU", "FR", "US"])
        self.assertEqual(self.files["composers/wolfgang-amadeus-mozart.json"]["countries"], ["AT"])

    def test_one_work(self):
        w = self.files["works/wolfgang-amadeus-mozart-requiem-in-d-minor.json"]
        self.assertEqual((w["title"]["en"], w["title"]["fr"], w["year"], w["approximate"]), ("Requiem in D minor", "Requiem en ré mineur", 1791, False))
        self.assertIn(("Levin", 1991), [(v["name"], v["year"]) for v in w["versions"]])
        self.assertEqual(self.files["index.json"]["stats"]["works"], len(self.db["works"]))


if __name__ == "__main__":
    unittest.main()
