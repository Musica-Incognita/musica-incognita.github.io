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


if __name__ == "__main__":
    unittest.main()
