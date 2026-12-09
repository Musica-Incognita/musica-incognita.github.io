"""Tests de scripts/enrich.py sans réseau : un échec réseau ne doit jamais être mis en cache comme « rien trouvé »."""
import io
import json
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import enrich  # noqa: E402


def http_error(code):
    return urllib.error.HTTPError("https://musicbrainz.org/x", code, "err", {}, io.BytesIO())


class TestGet(unittest.TestCase):
    def setUp(self):
        os.environ["MB_GAP"] = "0"
        self.sleep = mock.patch.object(enrich.time, "sleep").start()
        self.addCleanup(mock.patch.stopall)

    def test_repeated_503_raises(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(503)):
            with self.assertRaises(enrich.NetworkError):
                enrich.get("https://musicbrainz.org/x")

    def test_network_down_raises(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(enrich.NetworkError):
                enrich.get("https://musicbrainz.org/x")

    def test_404_is_a_definitive_answer(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(404)):
            self.assertIsNone(enrich.get("https://musicbrainz.org/x"))

    def test_retry_then_success(self):
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = json.dumps({"artists": []}).encode()
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=[http_error(503), ok]):
            self.assertEqual(enrich.get("https://musicbrainz.org/x"), {"artists": []})


class TestStageMb(unittest.TestCase):
    def test_failure_not_cached(self):
        saved = {}
        with mock.patch.object(enrich, "jload", return_value={}), \
             mock.patch.object(enrich, "jsave", side_effect=lambda n, o: saved.update(o)), \
             mock.patch.object(enrich, "get", side_effect=enrich.NetworkError("x")):
            enrich.stage_mb({"anohni": {"id": "anohni", "name": "ANOHNI", "country": "US"}})
        self.assertNotIn("anohni", saved)


class TestChoose(unittest.TestCase):
    """Choix du candidat MusicBrainz, sans réseau (caches simulés)."""

    @staticmethod
    def c(mbid, score, country=None, area=None, begin=""):
        return {"mbid": mbid, "name": "X", "score": score, "country": country, "area": area, "begin": begin, "dis": ""}

    def choose(self, cands, country="GB", albums=(), rgs=None):
        a = {"id": "x", "name": "X", "country": country, "albums": [{"t": t, "y": 1990} for t in albums]}
        return enrich.choose(a, {"x": cands}, rgs or {})["mbid"]

    def test_unknown_country_not_penalized(self):
        # Sting : le bon candidat n'a qu'une zone (« England »), l'homonyme rien du tout
        self.assertEqual(self.choose([self.c("disco", 66), self.c("sting", 99, area="England")]), "sting")

    def test_same_country_homonym_does_not_beat_clear_score(self):
        # Rancid : groupe de goregrind du même pays (65) contre le groupe punk de Berkeley sans pays (88)
        self.assertEqual(self.choose([self.c("okla", 65, "US"), self.c("rancid", 88, area="Berkeley")], "US"), "rancid")

    def test_country_breaks_close_scores(self):
        self.assertEqual(self.choose([self.c("autre", 70, area="Paris"), self.c("local", 66, "GB")]), "local")

    def test_foreign_without_album_is_a_homonym(self):
        self.assertEqual(self.choose([self.c("ailleurs", 95, "US"), self.c("ici", 60, "GB")]), "ici")

    def test_ambiguous_name_left_unidentified(self):
        # DDT (Russie) : le groupe russe n'est pas dans les résultats ; un groupe espagnol (62) mieux noté que le
        # groupe canadien sans pays (60) : le nom est ambigu, pas d'identification
        a = {"id": "x", "name": "DDT", "country": "RU", "albums": []}
        cands = [self.c("es", 62, "ES"), self.c("ca", 60, area="Vancouver")]
        self.assertIsNone(enrich.choose(a, {"x": cands}, {}))

    def test_album_found_beats_score(self):
        # Arca : rattachée à l'Espagne sur MusicBrainz, retrouvée par ses albums
        rgs = {"arca": [{"t": "Xen", "id": "1", "type": "Album", "y": 2014}]}
        cands = [self.c("arca", 75, "ES"), self.c("roumain", 58, area="Timișoara")]
        self.assertEqual(self.choose(cands, "VE", ["Xen"], rgs), "arca")


if __name__ == "__main__":
    unittest.main()
