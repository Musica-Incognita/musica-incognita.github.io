"""Tests of scripts/enrich.py without the network: a network failure must never be cached as “nothing found”."""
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


class Ends(unittest.TestCase):
    """life stage: end dates."""

    def test_from_oldest_to_newest(self):
        mb = {"a": {"mbid": "1", "begin": 1990}, "b": {"mbid": "2", "begin": None}, "c": {"mbid": "3", "begin": 1685}, "d": {"mbid": "3", "begin": 1685}}
        self.assertEqual(enrich.life_order(mb), ["3", "1", "2"])

    def test_end_year(self):
        self.assertEqual(enrich.end_year({"life-span": {"end": "1970-04-10", "ended": True}}), 1970)
        self.assertIsNone(enrich.end_year({"life-span": {"begin": "1991", "ended": None}}))
        self.assertIsNone(enrich.end_year({"life-span": {"ended": True}}))
        self.assertIsNone(enrich.end_year({}))


class WikidataByTitle(unittest.TestCase):
    """name_match(): Wikidata item found through the exact title of the article (artists without an item for their MBID)."""
    a = {"name": "Trace", "countries": ["GB"], "albums": [{"y": 1997}]}

    @staticmethod
    def e(title, cc=(), year=None, human=True):
        return {"wiki": {"en": title}, "cc": list(cc), "year": year, "sex": [], "human": human}

    def test_single_matching_candidate(self):
        m = enrich.name_match(self.a, {"Q1": self.e("Trace (musician)", ["GB"], 1970), "Q2": self.e("Trace (band)", ["NL"], 1974, False)})
        self.assertEqual(m[0], "Q1")

    def test_without_country_or_year_rejected(self):
        # without a country or a year, nothing ties the item to the page, even with the exact name (namesake: “Cheng Yi”)
        self.assertIsNone(enrich.name_match(self.a, {"Q2": self.e("Trace (band)", human=False)}))
        self.assertIsNone(enrich.name_match(self.a, {"Q3": self.e("Trace", human=False)}))

    def test_non_music_suffix_rejected(self):
        e = self.e("Trace", ["GB"], 1970); e["wiki"]["fr"] = "Trace (nageur)"
        self.assertIsNone(enrich.name_match(self.a, {"Q1": e}))

    def test_type_and_years(self):
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970)}, "Group"))  # person / band
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1900)}))  # born 97 years before the album
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970), "Q4": self.e("Trace", ["GB"], 1975)}))
        # person aged 7 at the first album (the guitarist Hiroshi Suzuki instead of the trombonist); band of the same year: kept
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1990)}))
        self.assertEqual(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1990, False)})[0], "Q1")
        # birth known to MusicBrainz: within two years
        self.assertEqual(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970)}, begin=1971)[0], "Q1")
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970)}, begin=1960))

    def test_article_in_another_language(self):
        # unknown suffix (“밴드”: band) in a language the site does not have: no reason to reject
        e = {**self.e("x", ["KR"], 1986, False), "wiki": {"ko": "어떤날 (밴드)"}}
        self.assertEqual(enrich.name_match({"name": "Eoddeonnal", "countries": ["KR"], "albums": [{"y": 1986}]}, {"Q1": e})[0], "Q1")


class Requests(unittest.TestCase):
    def setUp(self):
        os.environ["MB_GAP"] = "0"
        self.sleep = mock.patch.object(enrich.time, "sleep").start()
        self.addCleanup(mock.patch.stopall)

    def test_repeated_503_raise_an_error(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(503)):
            with self.assertRaises(enrich.NetworkError):
                enrich.get("https://musicbrainz.org/x")

    def test_network_down_raises_an_error(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(enrich.NetworkError):
                enrich.get("https://musicbrainz.org/x")

    def test_404_is_a_final_answer(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(404)):
            self.assertIsNone(enrich.get("https://musicbrainz.org/x"))

    def test_temporary_refusal_never_taken_as_an_answer(self):
        # regression: a repeated 401 or 403 counted as “nothing found”, and the stages cached it for good
        for code in (401, 403):
            with self.subTest(code=code), mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(code)):
                with self.assertRaises(enrich.NetworkError):
                    enrich.get("https://musicbrainz.org/x")

    def test_retry_then_success(self):
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = json.dumps({"artists": []}).encode()
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=[http_error(503), ok]):
            self.assertEqual(enrich.get("https://musicbrainz.org/x"), {"artists": []})

    def test_truncated_answer_asked_again(self):
        bad, ok = mock.MagicMock(), mock.MagicMock()
        bad.__enter__.return_value.read.return_value = b'{"artists": ["coup'
        ok.__enter__.return_value.read.return_value = json.dumps({"artists": []}).encode()
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=[bad, ok]):
            self.assertEqual(enrich.get("https://musicbrainz.org/x"), {"artists": []})


class MbStage(unittest.TestCase):
    def test_failure_never_cached(self):
        saved = {}
        with mock.patch.object(enrich, "jload", return_value={}), \
             mock.patch.object(enrich, "jsave", side_effect=lambda n, o: saved.update(o)), \
             mock.patch.object(enrich, "get", side_effect=enrich.NetworkError("x")):
            enrich.stage_mb({"anohni": {"id": "anohni", "name": "ANOHNI", "countries": ["US"]}})
        self.assertNotIn("anohni", saved)


class WikiStage(unittest.TestCase):
    def test_network_failure_neither_stops_nor_is_cached(self):
        # regression: a Wikidata failure (NetworkError) stopped the whole command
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
            self.assertNotIn("_langs", saved)  # not marked as complete: asked again on the next run


class ArtistChoice(unittest.TestCase):
    """Choice of the MusicBrainz candidate, without the network (simulated caches)."""

    @staticmethod
    def c(mbid, score, country=None, area=None, begin=""):
        return {"mbid": mbid, "name": "X", "score": score, "country": country, "area": area, "begin": begin, "dis": ""}

    def choose(self, cands, country="GB", albums=(), rgs=None):
        a = {"id": "x", "name": "X", "countries": [country], "albums": [{"t": t, "y": 1990} for t in albums]}
        return enrich.choose(a, {"x": cands}, rgs or {})["mbid"]

    def test_unknown_country_not_penalised(self):
        # Sting: the right candidate only has an area (“England”), the namesake has nothing at all
        self.assertEqual(self.choose([self.c("disco", 66), self.c("sting", 99, area="England")]), "sting")

    def test_namesake_from_same_country_does_not_beat_a_clear_score(self):
        # Rancid: goregrind band from the same country (65) against the punk band from Berkeley without a country (88)
        self.assertEqual(self.choose([self.c("okla", 65, "US"), self.c("rancid", 88, area="Berkeley")], "US"), "rancid")

    def test_country_decides_between_close_scores(self):
        self.assertEqual(self.choose([self.c("other", 70, area="Paris"), self.c("local", 66, "GB")]), "local")

    def test_any_country_of_the_artist_counts(self):
        a = {"id": "x", "countries": ["GB", "LK"], "albums": []}
        self.assertEqual([enrich.foreign(a, {"country": c}) for c in ("GB", "LK", "US")], [False, False, True])

    def test_foreigner_without_album_is_a_namesake(self):
        self.assertEqual(self.choose([self.c("ailleurs", 95, "US"), self.c("ici", 60, "GB")]), "ici")

    def test_ambiguous_name_not_identified(self):
        # DDT (Russia): the Russian band is not in the results; a Spanish band (62) with a better score than the
        # Canadian band without a country (60): the name is ambiguous, no identification
        a = {"id": "x", "name": "DDT", "countries": ["RU"], "albums": []}
        cands = [self.c("es", 62, "ES"), self.c("ca", 60, area="Vancouver")]
        self.assertIsNone(enrich.choose(a, {"x": cands}, {}))

    def test_album_found_wins_over_the_score(self):
        # Arca: attached to Spain on MusicBrainz, found through her albums
        rgs = {"arca": [{"t": "Xen", "id": "1", "type": "Album", "y": 2014}]}
        cands = [self.c("arca", 75, "ES"), self.c("roumain", 58, area="Timișoara")]
        self.assertEqual(self.choose(cands, "VE", ["Xen"], rgs), "arca")


class ImposedId(unittest.TestCase):
    """Id imposed by data/overrides.json (“mbid”): wins over choose(), None = no identification."""

    def test_imposed_id_wins_over_the_choice(self):
        a = {"id": "x", "name": "Bravo", "countries": ["RU"], "albums": [], "pin": "ru"}
        cands = [ArtistChoice.c("ar", 58, area="Buenos Aires"), ArtistChoice.c("ru", 100, "RU")]
        self.assertEqual(enrich.choose(a, {"x": cands}, {})["mbid"], "ru")
        self.assertIsNone(enrich.choose(dict(a, pin=None), {"x": cands}, {}))
        self.assertIsNone(enrich.choose(dict(a, pin="absent"), {"x": cands}, {}))  # not searched yet: stage_mb

    def test_mb_stage_fetches_the_imposed_id(self):
        saved = {}
        cand = {"bravo": [ArtistChoice.c("ar", 58, area="Buenos Aires")]}
        page = {"id": "ru", "name": "Браво", "country": "RU", "type": "Group", "life-span": {"begin": "1983-03-18"}}
        with mock.patch.object(enrich, "jload", return_value=cand), \
             mock.patch.object(enrich, "jsave", side_effect=lambda n, o: saved.update(json.loads(json.dumps(o)))), \
             mock.patch.object(enrich, "get", return_value=page) as get:
            enrich.stage_mb({"bravo": {"id": "bravo", "name": "Bravo", "countries": ["RU"], "pin": "ru"}})
        get.assert_called_once()
        self.assertIn("/artist/ru?", get.call_args[0][0])
        self.assertEqual([(c["mbid"], c["score"], c["begin"]) for c in saved["bravo"]], [("ar", 58, ""), ("ru", 100, "1983")])

    def test_overrides_read(self):
        with mock.patch.object(enrich.build, "parse_seeds", return_value=(None, None, {"x": {"id": "x"}, "y": {"id": "y"}}, None)), \
             mock.patch.object(enrich.build, "load_json", return_value={"x": {"mbid": None}, "y": {"countries": ["FR"], "album_mbid": {"T": "id"}}}):
            arts = enrich.load_artists()
        self.assertEqual(("pin" in arts["x"], arts["x"].get("pin"), "pin" in arts["y"]), (True, None, False))
        self.assertEqual(arts["y"]["album_ids"], {"T": "id"})  # album with the same title as another one by the artist


class FamilyTies(unittest.TestCase):
    def test_one_line_per_pair_relative_first(self):
        rows = [("Q2", "P22", "Q1"), ("Q1", "P40", "Q2"), ("Q2", "P1038", "Q1"), ("Q3", "P3373", "Q2"), ("Q3", "P22", "Q9"), ("Q3", "P26", "Q1"), ("Q3", "P26", "Q2")]
        self.assertEqual(enrich.family_pairs(rows, {"Q1": {"john"}, "Q2": {"sean"}, "Q3": {"julian"}}),
                         [["john", "julian", "spouse"], ["john", "sean", "parent"], ["julian", "sean", "sibling"]])


class AlbumMatching(unittest.TestCase):
    @staticmethod
    def rg(id, t, type, y):
        return {"id": id, "t": t, "type": type, "y": y}

    def test_album_preferred_to_the_single_of_the_same_title(self):
        # Back in Black: the single (1980, same year) must not come before the album
        rgs = [self.rg("single", "Back in Black", "Single", 1980), self.rg("album", "Back in Black", "Album", 1980)]
        self.assertEqual(enrich.match_album("Back in Black", rgs, 1980)["id"], "album")
        # single reissued closer to the year of an approximate seed: the album is still preferred
        rgs = [self.rg("single", "Trans-Europe Express", "Single", 1977), self.rg("album", "Trans-Europe Express", "Album", 1976)]
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs, 1977)["id"], "album")

    def test_single_from_another_year_is_not_the_album(self):
        rgs = [self.rg("single", "Trans Europe Express", "Single", 1999)]
        self.assertIsNone(enrich.match_album("Trans-Europe Express", rgs, 1977))
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs, 1999)["id"], "single")
        # without a year (choice of the candidate): the single still proves that the artist is the right one
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs)["id"], "single")

    def test_inclusion_far_from_the_year_is_a_compilation(self):
        rgs = [self.rg("compil", "Trans Europe Express / Numbers / Musique Non Stop / Homecomputer", None, 1997)]
        self.assertIsNone(enrich.match_album("Trans-Europe Express", rgs, 1977))
        rgs = [self.rg("sub", "Perdition City: Music to an Interior Film", "Album", 2000)]
        self.assertEqual(enrich.match_album("Perdition City", rgs, 2000)["id"], "sub")

    def test_seeds_type_chooses_the_ep(self):
        rgs = [self.rg("album", "Spaces", "Album", 2010), self.rg("ep", "Spaces", "EP", 2009)]
        self.assertEqual(enrich.match_album("Spaces", rgs, 2009, "EP")["id"], "ep")
        self.assertEqual(enrich.match_album("Spaces", rgs, 2009)["id"], "album")

    def test_remix_not_matched_by_inclusion(self):
        rgs = [self.rg("remodel", "Thousand Knives (Thundercat remodel)", "Single", 2022)]
        self.assertIsNone(enrich.match_album("Thousand Knives", rgs, 1978))
        rgs = [self.rg("deluxe", "Thousand Knives of Ryuichi Sakamoto", "Album", 1978)]
        self.assertEqual(enrich.match_album("Thousand Knives", rgs, 1978)["id"], "deluxe")


if __name__ == "__main__":
    unittest.main()
