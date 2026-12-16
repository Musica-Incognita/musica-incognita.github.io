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


class Fins(unittest.TestCase):
    """Étape life : dates de fin."""

    def test_des_plus_anciens_aux_plus_recents(self):
        mb = {"a": {"mbid": "1", "begin": 1990}, "b": {"mbid": "2", "begin": None}, "c": {"mbid": "3", "begin": 1685}, "d": {"mbid": "3", "begin": 1685}}
        self.assertEqual(enrich.life_order(mb), ["3", "1", "2"])

    def test_annee_de_fin(self):
        self.assertEqual(enrich.end_year({"life-span": {"end": "1970-04-10", "ended": True}}), 1970)
        self.assertIsNone(enrich.end_year({"life-span": {"begin": "1991", "ended": None}}))
        self.assertIsNone(enrich.end_year({"life-span": {"ended": True}}))
        self.assertIsNone(enrich.end_year({}))


class WikidataParTitre(unittest.TestCase):
    """name_match() : élément Wikidata trouvé par le titre exact de l'article (artistes sans élément par leur MBID)."""
    a = {"name": "Trace", "country": "GB", "albums": [{"y": 1997}]}

    @staticmethod
    def e(title, cc=(), year=None, human=True):
        return {"wiki": {"en": title}, "cc": list(cc), "year": year, "sex": [], "human": human}

    def test_un_seul_candidat_concordant(self):
        m = enrich.name_match(self.a, {"Q1": self.e("Trace (musician)", ["GB"], 1970), "Q2": self.e("Trace (band)", ["NL"], 1974, False)})
        self.assertEqual(m[0], "Q1")

    def test_sans_pays_ni_annee_ecarte(self):
        # sans pays ni année, rien ne rattache l'élément à la fiche, même au nom exact (homonyme : « Cheng Yi »)
        self.assertIsNone(enrich.name_match(self.a, {"Q2": self.e("Trace (band)", human=False)}))
        self.assertIsNone(enrich.name_match(self.a, {"Q3": self.e("Trace", human=False)}))

    def test_suffixe_hors_musique_ecarte(self):
        e = self.e("Trace", ["GB"], 1970); e["wiki"]["fr"] = "Trace (nageur)"
        self.assertIsNone(enrich.name_match(self.a, {"Q1": e}))

    def test_nature_et_annees(self):
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970)}, "Group"))  # personne / groupe
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1900)}))  # né 97 ans avant l'album
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970), "Q4": self.e("Trace", ["GB"], 1975)}))
        # personne de 7 ans au premier album (le guitariste Hiroshi Suzuki pour le tromboniste) ; groupe de la même année : gardé
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1990)}))
        self.assertEqual(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1990, False)})[0], "Q1")
        # naissance connue de MusicBrainz : à deux ans près
        self.assertEqual(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970)}, begin=1971)[0], "Q1")
        self.assertIsNone(enrich.name_match(self.a, {"Q1": self.e("Trace", ["GB"], 1970)}, begin=1960))

    def test_article_dans_une_autre_langue(self):
        # suffixe inconnu (« 밴드 » : groupe) d'une langue hors du site : pas un motif de rejet
        e = {**self.e("x", ["KR"], 1986, False), "wiki": {"ko": "어떤날 (밴드)"}}
        self.assertEqual(enrich.name_match({"name": "Eoddeonnal", "country": "KR", "albums": [{"y": 1986}]}, {"Q1": e})[0], "Q1")


class Requetes(unittest.TestCase):
    def setUp(self):
        os.environ["MB_GAP"] = "0"
        self.sleep = mock.patch.object(enrich.time, "sleep").start()
        self.addCleanup(mock.patch.stopall)

    def test_503_repetes_levent_une_erreur(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(503)):
            with self.assertRaises(enrich.NetworkError):
                enrich.get("https://musicbrainz.org/x")

    def test_reseau_coupe_leve_une_erreur(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(enrich.NetworkError):
                enrich.get("https://musicbrainz.org/x")

    def test_404_est_une_reponse_definitive(self):
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(404)):
            self.assertIsNone(enrich.get("https://musicbrainz.org/x"))

    def test_refus_passager_jamais_pris_pour_une_reponse(self):
        # régression : un 401 ou un 403 répété valait « rien trouvé », et les étapes le mettaient en cache pour de bon
        for code in (401, 403):
            with self.subTest(code=code), mock.patch.object(enrich.urllib.request, "urlopen", side_effect=http_error(code)):
                with self.assertRaises(enrich.NetworkError):
                    enrich.get("https://musicbrainz.org/x")

    def test_nouvel_essai_puis_succes(self):
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = json.dumps({"artists": []}).encode()
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=[http_error(503), ok]):
            self.assertEqual(enrich.get("https://musicbrainz.org/x"), {"artists": []})

    def test_reponse_tronquee_redemandee(self):
        bad, ok = mock.MagicMock(), mock.MagicMock()
        bad.__enter__.return_value.read.return_value = b'{"artists": ["coup'
        ok.__enter__.return_value.read.return_value = json.dumps({"artists": []}).encode()
        with mock.patch.object(enrich.urllib.request, "urlopen", side_effect=[bad, ok]):
            self.assertEqual(enrich.get("https://musicbrainz.org/x"), {"artists": []})


class EtapeMb(unittest.TestCase):
    def test_echec_jamais_en_cache(self):
        saved = {}
        with mock.patch.object(enrich, "jload", return_value={}), \
             mock.patch.object(enrich, "jsave", side_effect=lambda n, o: saved.update(o)), \
             mock.patch.object(enrich, "get", side_effect=enrich.NetworkError("x")):
            enrich.stage_mb({"anohni": {"id": "anohni", "name": "ANOHNI", "country": "US"}})
        self.assertNotIn("anohni", saved)


class EtapeWiki(unittest.TestCase):
    def test_panne_reseau_ni_arret_ni_cache(self):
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


class ChoixArtiste(unittest.TestCase):
    """Choix du candidat MusicBrainz, sans réseau (caches simulés)."""

    @staticmethod
    def c(mbid, score, country=None, area=None, begin=""):
        return {"mbid": mbid, "name": "X", "score": score, "country": country, "area": area, "begin": begin, "dis": ""}

    def choose(self, cands, country="GB", albums=(), rgs=None):
        a = {"id": "x", "name": "X", "country": country, "albums": [{"t": t, "y": 1990} for t in albums]}
        return enrich.choose(a, {"x": cands}, rgs or {})["mbid"]

    def test_pays_inconnu_non_penalise(self):
        # Sting : le bon candidat n'a qu'une zone (« England »), l'homonyme rien du tout
        self.assertEqual(self.choose([self.c("disco", 66), self.c("sting", 99, area="England")]), "sting")

    def test_homonyme_du_meme_pays_ne_bat_pas_un_score_net(self):
        # Rancid : groupe de goregrind du même pays (65) contre le groupe punk de Berkeley sans pays (88)
        self.assertEqual(self.choose([self.c("okla", 65, "US"), self.c("rancid", 88, area="Berkeley")], "US"), "rancid")

    def test_pays_departage_des_scores_proches(self):
        self.assertEqual(self.choose([self.c("autre", 70, area="Paris"), self.c("local", 66, "GB")]), "local")

    def test_etranger_sans_album_est_un_homonyme(self):
        self.assertEqual(self.choose([self.c("ailleurs", 95, "US"), self.c("ici", 60, "GB")]), "ici")

    def test_nom_ambigu_non_identifie(self):
        # DDT (Russie) : le groupe russe n'est pas dans les résultats ; un groupe espagnol (62) mieux noté que le
        # groupe canadien sans pays (60) : le nom est ambigu, pas d'identification
        a = {"id": "x", "name": "DDT", "country": "RU", "albums": []}
        cands = [self.c("es", 62, "ES"), self.c("ca", 60, area="Vancouver")]
        self.assertIsNone(enrich.choose(a, {"x": cands}, {}))

    def test_album_trouve_prime_sur_le_score(self):
        # Arca : rattachée à l'Espagne sur MusicBrainz, retrouvée par ses albums
        rgs = {"arca": [{"t": "Xen", "id": "1", "type": "Album", "y": 2014}]}
        cands = [self.c("arca", 75, "ES"), self.c("roumain", 58, area="Timișoara")]
        self.assertEqual(self.choose(cands, "VE", ["Xen"], rgs), "arca")


class IdentifiantImpose(unittest.TestCase):
    """Identifiant imposé par data/overrides.json (« mbid ») : prime sur choose(), None = pas d'identification."""

    def test_identifiant_impose_prime_sur_le_choix(self):
        a = {"id": "x", "name": "Bravo", "country": "RU", "albums": [], "pin": "ru"}
        cands = [ChoixArtiste.c("ar", 58, area="Buenos Aires"), ChoixArtiste.c("ru", 100, "RU")]
        self.assertEqual(enrich.choose(a, {"x": cands}, {})["mbid"], "ru")
        self.assertIsNone(enrich.choose(dict(a, pin=None), {"x": cands}, {}))
        self.assertIsNone(enrich.choose(dict(a, pin="absent"), {"x": cands}, {}))  # pas encore cherché : stage_mb

    def test_etape_mb_va_chercher_l_identifiant_impose(self):
        saved = {}
        cand = {"bravo": [ChoixArtiste.c("ar", 58, area="Buenos Aires")]}
        fiche = {"id": "ru", "name": "Браво", "country": "RU", "type": "Group", "life-span": {"begin": "1983-03-18"}}
        with mock.patch.object(enrich, "jload", return_value=cand), \
             mock.patch.object(enrich, "jsave", side_effect=lambda n, o: saved.update(json.loads(json.dumps(o)))), \
             mock.patch.object(enrich, "get", return_value=fiche) as get:
            enrich.stage_mb({"bravo": {"id": "bravo", "name": "Bravo", "country": "RU", "pin": "ru"}})
        get.assert_called_once()
        self.assertIn("/artist/ru?", get.call_args[0][0])
        self.assertEqual([(c["mbid"], c["score"], c["begin"]) for c in saved["bravo"]], [("ar", 58, ""), ("ru", 100, "1983")])

    def test_overrides_lus(self):
        with mock.patch.object(enrich.build, "parse_seeds", return_value=(None, None, {"x": {"id": "x"}, "y": {"id": "y"}}, None)), \
             mock.patch.object(enrich.build, "load_json", return_value={"x": {"mbid": None}, "y": {"country": "FR", "album_mbid": {"T": "id"}}}):
            arts = enrich.load_artists()
        self.assertEqual(("pin" in arts["x"], arts["x"].get("pin"), "pin" in arts["y"]), (True, None, False))
        self.assertEqual(arts["y"]["album_ids"], {"T": "id"})  # album de même titre qu'un autre de l'artiste


class Parente(unittest.TestCase):
    def test_une_ligne_par_paire_le_parent_d_abord(self):
        rows = [("Q2", "P22", "Q1"), ("Q1", "P40", "Q2"), ("Q2", "P1038", "Q1"), ("Q3", "P3373", "Q2"), ("Q3", "P22", "Q9"), ("Q3", "P26", "Q1"), ("Q3", "P26", "Q2")]
        self.assertEqual(enrich.family_pairs(rows, {"Q1": {"john"}, "Q2": {"sean"}, "Q3": {"julian"}}),
                         [["john", "julian", "spouse"], ["john", "sean", "parent"], ["julian", "sean", "sibling"]])


class RapprochementAlbum(unittest.TestCase):
    @staticmethod
    def rg(id, t, type, y):
        return {"id": id, "t": t, "type": type, "y": y}

    def test_album_prefere_au_single_de_meme_titre(self):
        # Back in Black : le single (1980, même année) ne doit pas passer devant l'album
        rgs = [self.rg("single", "Back in Black", "Single", 1980), self.rg("album", "Back in Black", "Album", 1980)]
        self.assertEqual(enrich.match_album("Back in Black", rgs, 1980)["id"], "album")
        # single réédité plus proche de l'année d'une seed approximative : l'album reste préféré
        rgs = [self.rg("single", "Trans-Europe Express", "Single", 1977), self.rg("album", "Trans-Europe Express", "Album", 1976)]
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs, 1977)["id"], "album")

    def test_single_d_une_autre_annee_n_est_pas_l_album(self):
        rgs = [self.rg("single", "Trans Europe Express", "Single", 1999)]
        self.assertIsNone(enrich.match_album("Trans-Europe Express", rgs, 1977))
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs, 1999)["id"], "single")
        # sans année (choix du candidat) : le single prouve encore que l'artiste est le bon
        self.assertEqual(enrich.match_album("Trans-Europe Express", rgs)["id"], "single")

    def test_inclusion_loin_de_l_annee_est_une_compilation(self):
        rgs = [self.rg("compil", "Trans Europe Express / Numbers / Musique Non Stop / Homecomputer", None, 1997)]
        self.assertIsNone(enrich.match_album("Trans-Europe Express", rgs, 1977))
        rgs = [self.rg("sub", "Perdition City: Music to an Interior Film", "Album", 2000)]
        self.assertEqual(enrich.match_album("Perdition City", rgs, 2000)["id"], "sub")

    def test_nature_des_seeds_choisit_ep(self):
        rgs = [self.rg("album", "Spaces", "Album", 2010), self.rg("ep", "Spaces", "EP", 2009)]
        self.assertEqual(enrich.match_album("Spaces", rgs, 2009, "EP")["id"], "ep")
        self.assertEqual(enrich.match_album("Spaces", rgs, 2009)["id"], "album")

    def test_remix_non_rapproche_par_inclusion(self):
        rgs = [self.rg("remodel", "Thousand Knives (Thundercat remodel)", "Single", 2022)]
        self.assertIsNone(enrich.match_album("Thousand Knives", rgs, 1978))
        rgs = [self.rg("deluxe", "Thousand Knives of Ryuichi Sakamoto", "Album", 1978)]
        self.assertEqual(enrich.match_album("Thousand Knives", rgs, 1978)["id"], "deluxe")


if __name__ == "__main__":
    unittest.main()
