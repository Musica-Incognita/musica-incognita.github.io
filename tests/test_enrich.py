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


class TestStageWiki(unittest.TestCase):
    def test_network_failure_neither_crashes_nor_is_cached(self):
        # régression : une panne de Wikidata (NetworkError) arrêtait toute la commande
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "data" / "cache"
            cache.mkdir(parents=True)
            (cache / "musicbrainz.json").write_text(json.dumps({"x": {"mbid": "m1"}}), encoding="utf-8")
            saved = {}
            with mock.patch.object(enrich, "ROOT", Path(tmp)), mock.patch.object(enrich, "jload", return_value={}), \
                 mock.patch.object(enrich, "jsave", side_effect=lambda n, o: saved.update(o)), \
                 mock.patch.object(enrich, "get", side_effect=enrich.NetworkError("x")):
                enrich.stage_wiki({})
            self.assertNotIn("m1", saved)
            self.assertNotIn("_langs", saved)  # pas marqué comme complet : redemandé au prochain passage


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


class TestPin(unittest.TestCase):
    """Identifiant imposé par data/overrides.json (« mbid ») : prime sur choose(), None = pas d'identification."""

    def test_pin_beats_choice(self):
        a = {"id": "x", "name": "Bravo", "country": "RU", "albums": [], "pin": "ru"}
        cands = [TestChoose.c("ar", 58, area="Buenos Aires"), TestChoose.c("ru", 100, "RU")]
        self.assertEqual(enrich.choose(a, {"x": cands}, {})["mbid"], "ru")
        self.assertIsNone(enrich.choose(dict(a, pin=None), {"x": cands}, {}))
        self.assertIsNone(enrich.choose(dict(a, pin="absent"), {"x": cands}, {}))  # pas encore cherché : stage_mb

    def test_stage_mb_fetches_pinned_artist(self):
        saved = {}
        cand = {"bravo": [TestChoose.c("ar", 58, area="Buenos Aires")]}
        fiche = {"id": "ru", "name": "Браво", "country": "RU", "type": "Group", "life-span": {"begin": "1983-03-18"}}
        with mock.patch.object(enrich, "jload", return_value=cand), \
             mock.patch.object(enrich, "jsave", side_effect=lambda n, o: saved.update(json.loads(json.dumps(o)))), \
             mock.patch.object(enrich, "get", return_value=fiche) as get:
            enrich.stage_mb({"bravo": {"id": "bravo", "name": "Bravo", "country": "RU", "pin": "ru"}})
        get.assert_called_once()
        self.assertIn("/artist/ru?", get.call_args[0][0])
        self.assertEqual([(c["mbid"], c["score"], c["begin"]) for c in saved["bravo"]], [("ar", 58, ""), ("ru", 100, "1983")])

    def test_overrides_read(self):
        with mock.patch.object(enrich.build, "parse_seeds", return_value=(None, None, {"x": {"id": "x"}, "y": {"id": "y"}}, None)), \
             mock.patch.object(enrich.build, "load_json", return_value={"x": {"mbid": None}, "y": {"country": "FR"}}):
            arts = enrich.load_artists()
        self.assertEqual(("pin" in arts["x"], arts["x"].get("pin"), "pin" in arts["y"]), (True, None, False))


class TestMatchAlbum(unittest.TestCase):
    @staticmethod
    def rg(id, t, type, y):
        return {"id": id, "t": t, "type": type, "y": y}

    def test_album_preferred_to_single_of_same_title(self):
        # Back in Black : le single (1980, même année) ne doit pas passer devant l'album
        rgs = [self.rg("single", "Back in Black", "Single", 1980), self.rg("album", "Back in Black", "Album", 1980)]
        self.assertEqual(enrich.match_album("Back in Black", rgs, 1980)["id"], "album")
        # single réédité plus proche de l'année d'une seed approximative : l'album reste préféré
        rgs = [self.rg("single", "Trans-Europe Express", "Single", 1977), self.rg("album", "Trans-Europe Express", "Album", 1976)]
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs, 1977)["id"], "album")

    def test_single_of_another_year_is_not_the_album(self):
        rgs = [self.rg("single", "Trans Europe Express", "Single", 1999)]
        self.assertIsNone(enrich.match_album("Trans-Europe Express", rgs, 1977))
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs, 1999)["id"], "single")
        # sans année (choix du candidat) : le single prouve encore que l'artiste est le bon
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs)["id"], "single")

    def test_inclusion_far_from_seed_year_is_a_compilation(self):
        rgs = [self.rg("compil", "Trans Europe Express / Numbers / Musique Non Stop / Homecomputer", None, 1997)]
        self.assertIsNone(enrich.match_album("Trans-Europe Express", rgs, 1977))
        rgs = [self.rg("sub", "Perdition City: Music to an Interior Film", "Album", 2000)]
        self.assertEqual(enrich.match_album("Perdition City", rgs, 2000)["id"], "sub")

    def test_seed_kind_selects_ep_or_single(self):
        rgs = [self.rg("album", "Spaces", "Album", 2010), self.rg("ep", "Spaces", "EP", 2009)]
        self.assertEqual(enrich.match_album("Spaces", rgs, 2009, "EP")["id"], "ep")
        self.assertEqual(enrich.match_album("Spaces", rgs, 2009)["id"], "album")
        # single de 1948 : à égalité avec l'album, l'année départage (pas de réédition de 2011)
        rgs = [self.rg("album", "Chicken Shack Boogie", "Album", 1978),
               self.rg("remaster", "Chicken-Shack Boogie (Digitally Remastered)", "Single", 2011)]
        self.assertEqual(enrich.match_album("Chicken Shack Boogie", rgs, 1948, "single")["id"], "album")

    def test_remix_not_matched_by_inclusion(self):
        rgs = [self.rg("remodel", "Thousand Knives (Thundercat remodel)", "Single", 2022)]
        self.assertIsNone(enrich.match_album("Thousand Knives", rgs, 1978))
        rgs = [self.rg("deluxe", "Thousand Knives of Ryuichi Sakamoto", "Album", 1978)]
        self.assertEqual(enrich.match_album("Thousand Knives", rgs, 1978)["id"], "deluxe")


if __name__ == "__main__":
    unittest.main()
