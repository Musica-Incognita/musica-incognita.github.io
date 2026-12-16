"""Tests de scripts/build.py (et des tables de charts.py / og.py) : lecture des seeds, classement agrégé, albums
affichés, base compacte. Lancés par check.py (aussi en CI) ou seuls : python3 -m unittest discover -s tests"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402


class Seeds:
    """Seeds de test dans un dossier temporaire, à la place de data/seeds/."""

    def __init__(self, **files):
        self.dir = Path(tempfile.mkdtemp())
        for name, text in files.items():
            (self.dir / f"{name}.txt").write_text(text, encoding="utf-8")

    def __enter__(self):
        self.old, build.SEEDS = build.SEEDS, self.dir
        self.warnings = []
        return build.parse_seeds(self.warnings.append), self.warnings

    def __exit__(self, *exc):
        build.SEEDS = self.old
        shutil.rmtree(self.dir)


BASE = """# FAMILY Rock
## Hard rock | hard-rock | 1968-1990 | Riffs.
Led Zeppelin | GB | | Led Zeppelin IV (1971); Physical Graffiti (1975); How the West Was Won (2003, live) > Deep Purple
Deep Purple | GB | | Machine Head (1972)
## Glam rock | glam-rock | 1971-1975 | Paillettes.
The Runaways | US | f | The Runaways (1976)
@Led Zeppelin : Physical Graffiti
"""


class Outils(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(build.slug("The Beatles"), "the-beatles")
        self.assertEqual(build.slug("t.A.T.u."), "t-a-t-u")
        self.assertEqual(build.slug("Motörhead"), "motorhead")
        self.assertTrue(build.slug("坂本龍一").startswith("a-"))  # aucun caractère latin : identifiant de secours

    def test_norm(self):
        self.assertEqual(build.norm("Simon & Garfunkel"), build.norm("Simon and Garfunkel"))
        self.assertEqual(build.norm("Björk!"), "bjork")

    def test_parse_albums(self):
        w = []
        albums = build.parse_albums("Rising Force (1984); Live in Leningrad (1989, live); Sans année", w.append, "x")
        self.assertEqual(albums[0], {"t": "Rising Force", "y": 1984})
        self.assertEqual(albums[1]["k"], "live")
        self.assertEqual(albums[2]["y"], None)
        self.assertEqual(len(w), 1)  # album sans année signalé

    def test_jamais_de_single(self):
        # « album » : studio, live, EP, compilation ou bande originale ; un single se remplace par le disque qui le contient
        w = []
        build.parse_albums("On a Ragga Tip (1992, single)", w.append, "SL2")
        self.assertEqual(len(w), 1)
        self.assertIn("refusée", w[0])
        artists = {"sl2": {"id": "sl2", "name": "SL2", "albums": [{"t": "On a Ragga Tip"}, {"t": "Classé", "c": ["nme #1"]}]}}
        mb = {"sl2": {"albums": {"On a Ragga Tip": {"single": True}, "Classé": {"single": True}}}}
        w = []
        build.single_warnings(artists, mb, w.append)
        self.assertEqual(len(w), 1)  # un album classé par la critique n'est pas un single
        for f in sorted((build.ROOT / "data" / "seeds").glob("*.txt")):
            for n, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                self.assertNotRegex(ligne, r"(?i)\(\d{4},\s*single\)", f"{f.name}:{n}")

    def test_titre_d_album_en_double_signale(self):
        w = []
        build.parse_albums("Weezer (1994); Pinkerton (1996); Weezer (2001)", w.append, "Weezer")
        self.assertEqual(len(w), 1)
        self.assertIn("titre en double", w[0])
        w = []
        build.parse_albums("Weezer (Blue Album) (1994); Weezer (Green Album) (2001)", w.append, "Weezer")
        self.assertEqual(w, [])

    def test_albums_affiches(self):
        self.assertEqual([build.albums_for(n) for n in (None, 2, 3, 4, 6, 7)], [3, 1, 1, 2, 2, 3])


class ArtistesProches(unittest.TestCase):
    def test_chaque_sous_genre_est_represente(self):
        # Ulver : dix voisins de black metal plus proches, quatre de trip-hop ensuite -> trois de trip-hop ajoutés, rang gardé
        arts = {**{f"bm{i}": {"subs": ["black-metal"]} for i in range(12)}, **{f"th{i}": {"subs": ["trip-hop"]} for i in range(4)}}
        ulver, ranked = {"subs": ["black-metal", "trip-hop"]}, list(arts)
        dix = [f"bm{i}" for i in range(10)]
        self.assertEqual(build.pick_related(ulver, ranked, arts), dix + ["th0", "th1", "th2"])
        # un seul sous-genre : les dix premiers ; sous-genre trop petit : tous ses artistes
        self.assertEqual(build.pick_related({"subs": ["black-metal"]}, ranked, arts), dix)
        self.assertEqual(build.pick_related({"subs": ["black-metal", "dub"]}, ranked, {**arts, "th3": {"subs": ["dub"]}}), dix + ["th3"])


    def test_groupe_et_membres(self):
        # John et Paul ont une fiche, pas Stuart : le groupe et chacun d'eux, et eux deux ; groupe sans fiche ignoré
        arts = {i: {"id": i, "mbid": i[0]} for i in ("beatles", "john", "paul")}
        people = [{"mbid": m} for m in ("j", "p", "stuart")]
        self.assertEqual(build.band_links(arts, {"beatles": people, "quarrymen": people}),
                         {("beatles", "john"): "g", ("beatles", "paul"): "g", ("john", "paul"): "m"})
        # sens du lien : toujours (groupe, membre), même quand le membre vient avant dans l'alphabet
        self.assertEqual(build.band_links(arts, {"paul": [{"mbid": "j"}]}), {("paul", "john"): "g"})
        # membres de deux groupes, dont l'un est membre de l'autre : groupe et membre l'emporte
        self.assertEqual(build.band_links(arts, {"beatles": people, "paul": [{"mbid": "j"}]}),
                         {("beatles", "john"): "g", ("beatles", "paul"): "g", ("paul", "john"): "g"})
        # musicien de tournée écarté à la main : ni lien avec le groupe, ni avec ses membres
        self.assertEqual(build.band_links(arts, {"beatles": people}, {"beatles": {"not_members": ["paul"]}}),
                         {("beatles", "john"): "g"})
        # membre ajouté à la main (deux fiches sur MusicBrainz), même si le groupe n'a pas de membre connu
        self.assertEqual(build.band_links(arts, {}, {"beatles": {"members": ["paul", "inconnu"]}}), {("beatles", "paul"): "g"})
        # parenté : d'après Wikidata, plus « family », moins « not_family » ; un parent sans fiche est ignoré
        self.assertEqual(build.family_links(arts, [["john", "paul", "sibling"], ["john", "julian", "parent"]],
                                            {"beatles": {"family": ["john"]}}), {("beatles", "john"): "p", ("john", "paul"): "p"})
        self.assertEqual(build.family_links(arts, [["john", "paul", "spouse"]]), {("john", "paul"): "c"})
        self.assertEqual(build.family_links(arts, [["john", "paul", "sibling"]], {"paul": {"not_family": ["john"]}}), {})
        # plus de dix membres : tous gardés, même au-delà de RELATED, et trois autres proches
        ranked = [f"m{i}" for i in range(16)]
        self.assertEqual(build.pick_related({"subs": []}, ranked, {}, band=11), ranked[:14])

    def test_distance_d_epoque_et_de_pays(self):
        f = lambda cc, *ys: {"country": cc, "albums": [{"y": y} for y in ys]}
        slowdive = f("GB", 1991, 1993)
        self.assertEqual(build.era(slowdive), 1992)
        self.assertEqual(build.distance(slowdive, f("GB", 1990)), 0)   # moins de 5 ans : à égalité, l'ordre des seeds départage
        self.assertEqual(build.distance(slowdive, f("IE", 1991)), 2)   # autre pays : comme 10 ans
        self.assertEqual(build.distance(slowdive, f("CA", 2017)), 7)
        self.assertLess(build.distance(slowdive, f("IE", 1991)), build.distance(slowdive, f("GB", 2017)))
        self.assertEqual(build.distance(slowdive, f("GB")), 3)         # sans album daté : 15 ans supposés


class LectureSeeds(unittest.TestCase):
    def test_lecture_de_base(self):
        with Seeds(a=BASE) as ((families, subgenres, artists, _), warnings):
            self.assertEqual(warnings, [])
            self.assertEqual([f["id"] for f in families], ["rock"])
            self.assertEqual(families[0]["subs"], ["hard-rock", "glam-rock"])
            lz = artists["led-zeppelin"]
            self.assertEqual(lz["subs"], ["hard-rock", "glam-rock"])  # référence @ : second sous-genre
            self.assertEqual(lz["seedSims"], ["Deep Purple"])
            self.assertEqual(lz["albums"][2]["k"], "live")
            glam = next(s for s in subgenres if s["id"] == "glam-rock")
            self.assertEqual(glam["picks"], {"led-zeppelin": 1})  # album mis en avant dans ce sous-genre
            self.assertEqual(artists["the-runaways"]["comp"], "f")

    def test_natures_et_artistes_des_classements(self):
        seeds = "# FAMILY Rock\n## Hard rock\nKiss | US | | * groupe\nBurial | GB | | Untrue (2007) [solo]\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertEqual(warnings, [])
            self.assertEqual((artists["kiss"]["type"], artists["kiss"]["albums"]), ("Group", []))
            self.assertEqual(artists["burial"]["type"], "Person")
            self.assertEqual(artists["burial"]["albums"][0]["t"], "Untrue")

    def test_doublon_devient_reference(self):
        seeds = BASE + "## Blues rock\nDeep Purple | GB | | In Rock (1970)\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertTrue(any("doublon" in w for w in warnings))
            self.assertEqual(artists["deep-purple"]["subs"], ["hard-rock", "blues-rock"])
            self.assertEqual(len(artists["deep-purple"]["albums"]), 1)

    def test_doublon_de_graphie_signale(self):
        seeds = BASE + "## Blues rock\nThe Deep Purple | GB | | Machine Head (1972)\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertEqual(len([w for w in warnings if "deux graphies" in w]), 1)

    def test_erreurs_signalees_avec_la_ligne(self):
        seeds = "## Orphelin\nX | GB | | A (2000)\n# FAMILY Rock\nY | GB | | B (2001)\n## Hard rock\nZ | GB | fm | C (2002)\n@Inconnu\n"
        with Seeds(a=seeds) as ((_, subgenres, artists, _), warnings):
            text = "\n".join(warnings)
            self.assertIn("a.txt:1 sous-genre avant tout « # FAMILY »", text)
            self.assertIn("a.txt:2 artiste avant tout « ## sous-genre »", text)
            self.assertIn("a.txt:4 artiste avant tout « ## sous-genre »", text)  # nouvelle famille : sous-genre à ouvrir
            self.assertIn("composition inconnue « fm »", text)
            self.assertIn("référence inconnue « Inconnu »", text)
            self.assertEqual(sorted(artists), ["z"])
            self.assertEqual([s["id"] for s in subgenres], ["hard-rock"])

    def test_sous_genre_limite_a_son_fichier(self):
        with Seeds(a=BASE, b="Orphan | US | | D (2003)\n") as ((_, _, artists, _), warnings):
            self.assertNotIn("orphan", artists)
            self.assertTrue(any("b.txt:1" in w for w in warnings))

    def test_identifiant_d_artiste_sans_lettre_latine(self):
        # « !!! » : identifiant choisi (ARTIST_IDS) ; un autre nom sans lettre ni chiffre est signalé
        seeds = "# FAMILY Punk\n## Dance-punk\n!!! | US | fx | Louden Up Now (2004)\n??? | US | | Album (2000)\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertIn("chk-chk-chk", artists)
            self.assertTrue(any("??? » : identifiant de secours" in w for w in warnings))

    def test_identifiant_de_sous_genre_explicite(self):
        seeds = "# FAMILY Rock\n## Rock psychédélique | psychedelic-rock | 1965-1972 | Fuzz.\nX | GB | | A (1967)\n" \
                "## Glam rock | 1971-1975 | Paillettes.\nY | GB | | B (1972)\n"
        with Seeds(a=seeds) as ((_, subgenres, _, _), warnings):
            self.assertEqual([(s["id"], s["era"], s["desc"]) for s in subgenres],
                             [("psychedelic-rock", "1965-1972", "Fuzz."), ("glam-rock", "1971-1975", "Paillettes.")])
            self.assertTrue(any("Glam rock" in w and "identifiant" in w for w in warnings))  # ancienne forme signalée

    def test_identifiant_de_famille_explicite(self):
        # « # FAMILY Nom | identifiant » : identifiant anglais, repris quand la famille est rouverte par son seul nom
        fams = "# FAMILY Électronique | electronic\n# FAMILY Rock\n"
        seeds = "# FAMILY Électronique\n## Techno\nJeff Mills | US | m | Waveform Transmission Vol. 1 (1992)\n" \
                "# FAMILY Électronique | autre\n"
        with Seeds(a=fams, b=seeds) as ((fams, subgenres, _, _), warnings):
            self.assertEqual([f["id"] for f in fams], ["electronic", "rock"])  # sans identifiant : tiré du nom
            self.assertEqual(subgenres[0]["family"], "electronic")
            self.assertTrue(any("identifiant « autre »" in w for w in warnings))

    def test_ordre_du_sous_genre_ordre_des_lignes(self):
        # ordre d'un sous-genre = ordre de ses lignes, références « @ » comprises, même vers un artiste défini plus loin
        seeds = BASE + "## Glam rock\n@Suzi Quatro\nSweet | GB | m | Desolation Boulevard (1974)\n"
        more = "# FAMILY Pop\n## Pop 70s\nSuzi Quatro | US | f | Suzi Quatro (1973)\n"
        with Seeds(a=seeds, b=more) as ((_, subgenres, artists, _), warnings):
            glam = next(s for s in subgenres if s["id"] == "glam-rock")
            self.assertEqual(glam["artists"], ["the-runaways", "led-zeppelin", "suzi-quatro", "sweet"])
            self.assertEqual(artists["suzi-quatro"]["subs"], ["pop-70s", "glam-rock"])  # sous-genre principal : sa définition
            self.assertEqual(warnings, [])

    def test_directives_retirees_signalees(self):
        with Seeds(a=BASE, z="# MOVE glam-rock -> Metal\n# ORDER Rock : glam-rock hard-rock\n") as ((fams, _, _, _), warnings):
            self.assertEqual(fams[0]["subs"], ["hard-rock", "glam-rock"])  # ignorées : ordre des blocs
            self.assertEqual(sum("directive retirée" in w for w in warnings), 2)


class DonneesRangees(unittest.TestCase):
    """Fichiers de data/ tenus à la main : rien de périmé, rien en vrac."""

    def test_corrections_par_artiste(self):
        o = json.loads((build.ROOT / "data" / "overrides.json").read_text(encoding="utf-8"),
                       object_pairs_hook=lambda p: self.assertEqual(len(p), len(dict(p)), "clé en double") or dict(p))
        ids = set()
        for f in sorted((build.ROOT / "data" / "seeds").glob("*.txt")):
            for n, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if ligne[:1] not in ("", "#"):
                    self.assertNotIn("’", ligne, f"{f.name}:{n} : apostrophe droite")
                    self.assertEqual(ligne, ligne.rstrip(), f"{f.name}:{n} : espace en fin de ligne")
                    if "|" in ligne:
                        nom = ligne.split("|")[0].strip()
                        ids.add(build.ARTIST_IDS.get(nom) or build.slug(nom))
        self.assertEqual(list(o), sorted(o))
        for k, v in o.items():
            self.assertIn("note", v, k)
            cites = {k}.union(*(v.get(c, []) for c in ("members", "not_members", "family", "not_family")))
            self.assertEqual(cites - ids, set(), f"{k} : fiche inconnue")

    def test_corrections_des_classements_utiles(self):
        credits = {e["artist"].replace("’", "'") for e in build.load_json(build.CACHE / "charts.json", [])}
        self.assertEqual([k for k in build.CHART_ARTIST_ALIASES if k not in credits], [])


class Classements(unittest.TestCase):
    """aggregate_charts() et trim_albums() sur un petit fichier de classements."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = build.CACHE, build.REPORTS
        build.CACHE, build.REPORTS = self.tmp, self.tmp

    def tearDown(self):
        build.CACHE, build.REPORTS = self.old
        shutil.rmtree(self.tmp)

    def lancer_classements(self, seeds, entries):
        (self.tmp / "charts.json").write_text(json.dumps(entries), encoding="utf-8")
        with Seeds(a=seeds) as ((_, subgenres, artists, _), _w):
            charts = build.aggregate_charts(artists)
        return charts, artists, subgenres

    @staticmethod
    def e(lst, pos, artist, album, y=None):
        return {"list": lst, "pos": pos, "artist": artist, "album": album, "y": y, "key": None, "an": build.norm(artist)}

    def test_regles_du_classement(self):
        seeds = ("# FAMILY Rock\n## Hard rock\nLed Zeppelin | GB | | Led Zeppelin IV (1971)\n"
                 "Deep Purple | GB | | Machine Head (1972)\nQueen | GB | | A Night at the Opera (1975)\n")
        e = self.e
        entries = [e("rs-500", 5, "Led Zeppelin", "Led Zeppelin IV"), e("nme-500", 9, "Led Zeppelin", "Led Zeppelin IV"),
                   e("rs-500", 40, "Deep Purple", "Machine Head"), e("paste-300", 60, "Deep Purple", "Machine Head"),
                   e("rs-500", 50, "Queen", "A Night at the Opera"),                      # un généraliste
                   e("rs-metal", 2, "Queen", "A Night at the Opera"),                    # + un de genre : poids 1,5
                   e("nme-500", 100, "Inconnu", "Album absent"), e("paste-300", 100, "Inconnu", "Album absent")]
        charts, artists, _ = self.lancer_classements(seeds, entries)
        ranked = [(g["t"], g["r"]) for g in charts["albums"]]
        self.assertEqual(ranked[0], ("Led Zeppelin IV", 1))
        self.assertIn(("Machine Head", 2), ranked)
        self.assertEqual(ranked[-1], ("A Night at the Opera", 4))  # poids total < 2 : après les albums de poids 2
        self.assertIn("Album absent", [t for t, _ in ranked])  # album hors base : gardé, sans fiche
        _, b, _ = self.lancer_classements("# FAMILY Rock\n## Pop\nThe Beatles | GB | | Help! (1965)\n",
                                          [e("rs-500", 1, "The Beatles", "Hard Day’s Night", 1964)])
        self.assertEqual(b["the-beatles"]["albums"][1]["t"], "A Hard Day's Night")  # apostrophe et titre redressés
        lz = artists["led-zeppelin"]["albums"][0]
        self.assertEqual(sorted(lz["c"]), ["nme-500 #9", "rs-500 #5"])  # badges posés sur la fiche

    def test_liste_nationale_limitee_aux_artistes_majeurs(self):
        # rs-indonesia : fiche exigée pour un artiste classé 20e ou mieux, ou cité pour 2 albums ; les autres sont ignorés, sans
        # donner leur album à un homonyme d'un autre pays, sauf s'ils ont déjà leur fiche
        e = self.e
        seeds = "# FAMILY Pop\n## Pop\nGigi | ET | f | Gigi (2001)\nBubi Chen | ID | m | Kedamaian (1990)\n"
        entries = [e("rs-indonesia", 20, "Vingtième", "A"), e("rs-indonesia", 21, "Vingt et unième", "B"),
                   e("rs-indonesia", 30, "Deux fois", "C"), e("rs-indonesia", 90, "Deux fois", "D"),
                   e("rs-indonesia", 46, "Gigi", "Dunia"), e("rs-indonesia", 63, "Bubi Chen", "Fabulous 5"),
                   e("rs-500", 400, "Loin", "E")]
        charts, artists, _ = self.lancer_classements(seeds, entries)
        absents = {l.split("\t")[0] for l in (self.tmp / "charts-artistes-absents.tsv").read_text(encoding="utf-8").splitlines()}
        self.assertEqual(absents, {"Vingtième", "Deux fois", "Loin"})
        self.assertEqual([x["t"] for x in artists["gigi"]["albums"]], ["Gigi"])
        self.assertEqual([x["t"] for x in artists["bubi-chen"]["albums"]], ["Kedamaian", "Fabulous 5"])
        self.assertEqual(next(l["n"] for l in charts["lists"] if l["id"] == "rs-indonesia"), 6)  # taille de la liste entière

    def test_liste_limitee_a_plusieurs_pays(self):
        # rs-latin-rock : 25e ou mieux ; une fiche d'un des pays de la liste garde son album, un homonyme d'ailleurs non
        e = self.e
        seeds = "# FAMILY Pop\n## Pop\nZoé | MX | m | Zoé (2001)\nPorter | GB | m | Night (1990)\n"
        entries = [e("rs-latin-rock", 25, "Dernier", "A"), e("rs-latin-rock", 26, "Trop loin", "B"),
                   e("rs-latin-rock", 40, "Zoé", "Memo Rex"), e("rs-latin-rock", 41, "Porter", "Atemahawke")]
        _, artists, _ = self.lancer_classements(seeds, entries)
        absents = {l.split("\t")[0] for l in (self.tmp / "charts-artistes-absents.tsv").read_text(encoding="utf-8").splitlines()}
        self.assertEqual(absents, {"Dernier"})
        self.assertEqual([x["t"] for x in artists["zoe"]["albums"]], ["Zoé", "Memo Rex"])
        self.assertEqual([x["t"] for x in artists["porter"]["albums"]], ["Night"])

    def test_sous_genre_trop_gros(self):
        # règle depuis la 3.4.0 : moins de 30 artistes par sous-genre (check.py échoue sinon)
        subs = [{"name": "Juste", "artists": ["x"] * 29}, {"name": "Trop", "artists": ["x"] * 30}]
        self.assertEqual(build.crowded(subs), ["Trop (30)"])

    def test_familles_de_moins_de_50_sous_genres(self):
        # 49 sous-genres au plus par famille : 50 ne passe pas
        fams = [{"name": n, "subs": ["x"] * k} for n, k in (("Juste", 49), ("Trop", 50))]
        self.assertEqual(build.crowded_families(fams), ["Trop (50)"])

    def test_albums_legers_a_la_suite_coupes_a_la_centaine(self):
        e = self.e
        # 249 albums cités une fois (positions 1 à 249) et un album cité deux fois, loin : 250 albums, 200 gardés
        entries = [e("rs-500", p, f"Artiste {p}", f"Album {p}") for p in range(1, 250)]
        entries += [e("rs-500", 400, "Double", "Deux fois"), e("nme-500", 400, "Double", "Deux fois")]
        charts, _, _ = self.lancer_classements("# FAMILY Rock\n## Hard rock\nX | GB | | Y (1970)\n", entries)
        albums = charts["albums"]
        self.assertEqual(len(albums), 200)  # dernière centaine complète
        self.assertEqual((albums[0]["t"], albums[0]["r"]), ("Deux fois", 1))  # poids 2 d'abord, malgré sa moyenne
        self.assertEqual([g["t"] for g in albums[1:3]], ["Album 1", "Album 2"])  # puis par position

    def test_ex_aequo(self):
        seeds = "# FAMILY Rock\n## Hard rock\nA | GB | | X (1970)\nB | GB | | Y (1971)\n"
        e = self.e
        charts, _, _ = self.lancer_classements(seeds, [e("rs-500", 20, "A", "X"), e("nme-500", 30, "A", "X"),
                                               e("rs-500", 30, "B", "Y"), e("nme-500", 20, "B", "Y")])
        self.assertEqual([g["r"] for g in charts["albums"]], [1, 1])  # ex æquo

    def test_inversion_artiste_album_reservee_a_nme(self):
        # régression : « Hollie Cook – Twice » (MOJO) rattaché au groupe Twice, artiste et album pris pour inversés
        seeds = ("# FAMILY Rock\n## Hard rock\nTwice | KR | | Fancy (2019)\n"
                 "Eric B. & Rakim | US | | Paid in Full (1987)\n")
        e = self.e
        charts, artists, _ = self.lancer_classements(seeds, [e("mojo-reggae", 31, "Hollie Cook", "Twice", 2014),
                                                     e("nme-500", 185, "Paid in Full", "Eric B & Rakim")])
        self.assertFalse(any("c" in a for a in artists["twice"]["albums"]))
        self.assertEqual(artists["eric-b-rakim"]["albums"][0]["c"], ["nme-500 #185"])  # NME inverse bien ses colonnes

    def test_album_classe_sans_annee(self):
        # régression : un album classé sans année recevait « y: null », que la base compacte omet (unpack ≠ db.json)
        charts, artists, _ = self.lancer_classements("# FAMILY Rock\n## Hard rock\nX | MX | | Y (1970)\n",
                                             [self.e("rs-latin-rock", 36, "X", "Sans date")])
        added = [x for x in artists["x"]["albums"] if x["t"] == "Sans date"]
        self.assertEqual(len(added), 1)
        self.assertNotIn("y", added[0])

    def test_albums_de_meme_titre_distincts(self):
        # Weezer : le Blue Album (1994) est classé, pas le Green Album (2001), même listé en premier
        seeds = "# FAMILY Rock\n## Power pop\nWeezer | US | m | Weezer (Green Album) (2001); Weezer (Blue Album) (1994)\n"
        e = self.e
        charts, artists, _ = self.lancer_classements(seeds, [e("rs-500", 294, "Weezer", "Weezer (The Blue Album)", 1994),
                                                     e("nme-500", 250, "Weezer", "Weezer", 1994)])
        self.assertEqual([(g["t"], g["y"]) for g in charts["albums"]], [("Weezer (Blue Album)", 1994)])
        green, blue = artists["weezer"]["albums"]
        self.assertNotIn("c", green)
        self.assertEqual(sorted(blue["c"]), ["nme-500 #250", "rs-500 #294"])

    def test_limite_garde_les_albums_du_classement_agrege(self):
        titles = [f"Album {i}" for i in range(1, 9)]
        seeds = "# FAMILY Rock\n## Art rock\nDavid Bowie | GB | | " + "; ".join(f"{t} ({1970 + i})" for i, t in enumerate(titles)) + "\n"
        entries = [self.e(lst, 10 + i, "David Bowie", t) for i, t in enumerate(titles) for lst in ("rs-500", "nme-500")]
        charts, artists, subgenres = self.lancer_classements(seeds, entries)
        build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS)
        self.assertEqual(len(artists["david-bowie"]["albums"]), 8)  # au-delà de MAX_ALBUMS : tous gardés

    def test_limite_selon_la_discographie(self):
        seeds = "# FAMILY Rock\n## Art rock\nX | GB | | A (1970); B (1971); C (1972); D (1973)\n"
        charts, artists, subgenres = self.lancer_classements(seeds, [])
        artists["x"]["disc"] = 3
        build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS)
        self.assertEqual([a["t"] for a in artists["x"]["albums"]], ["A"])  # petite discographie : 1 album

    def test_album_garde_malgre_les_albums_classes(self):
        seeds = "# FAMILY Pop\n## Pop\nCéline | CA | f | D'eux (1995); B (1996); C (1997)\n"
        e = self.e
        entries = [e("best-sellers", i, "Céline", t) for i, t in enumerate("BCE", 1)]
        for keep, titles in (({}, ["B", "C", "E"]), ({"celine": ["D'eux"]}, ["D'eux", "B", "C", "E"])):
            charts, artists, subgenres = self.lancer_classements(seeds, entries)
            build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS, keep)
            self.assertEqual([a["t"] for a in artists["celine"]["albums"]], titles)
        warned = []
        build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS, {"celine": ["Absent"]}, warned.append)
        self.assertEqual(len(warned), 1)


class Tables(unittest.TestCase):
    def test_tables_des_classements_coherentes(self):
        import charts
        self.assertEqual(set(charts.EXPECTED), set(build.CHARTS))
        for k, c in build.CHARTS.items():  # chaque liste : nom, libellé, adresse, taille ; poids 1 ou 0,5
            self.assertLessEqual({"id", "name", "short", "url", "size"}, set(c), k)
            self.assertIn(c.get("weight", 1), (1, .5), k)
            self.assertIn(len({"country", "keep_top", "keep_albums"} & set(c)), (0, 3), k)  # tout ou rien
        self.assertLessEqual(set(build.CHART_ARTIST_ALIASES.values()) & set(build.CHART_ARTIST_ALIASES), set())  # pas de chaîne
        self.assertNotIn("Wikipédia", build.publishers())



class Wikipedia(unittest.TestCase):
    """Articles Wikipédia : choix de l'élément Wikidata (wiki_item) et liens servis par langue (wiki_links)."""

    def test_un_seul_element(self):
        self.assertEqual(build.wiki_item({"name": "X"}, [{"q": "Q1", "wiki": {"en": "X"}, "year": 1990}], [].append)["wiki"], {"en": "X"})
        self.assertIsNone(build.wiki_item({"name": "X"}, [], [].append))

    def test_plusieurs_elements_departages_par_l_annee(self):
        # erreur de Wikidata : le MBID de Neil Young est aussi sur l'élément du physicien Thomas Young
        items = [{"q": "Q633", "wiki": {"en": "Neil Young"}, "year": 1945},
                 {"q": "Q25820", "wiki": {"en": "Thomas Young (scientist)"}, "year": 1773}]
        warns = []
        self.assertEqual(build.wiki_item({"name": "Neil Young", "begin": 1945}, items, warns.append)["wiki"], {"en": "Neil Young"})
        self.assertEqual(warns, [])
        # année inconnue, ou deux éléments plausibles : aucun lien, signalé
        self.assertIsNone(build.wiki_item({"name": "Neil Young"}, items, warns.append))
        items[1]["year"] = 1946
        self.assertIsNone(build.wiki_item({"name": "Neil Young", "begin": 1945}, items, warns.append))
        self.assertEqual(len(warns), 2)

    def test_langue_choisie_sinon_anglais_sinon_autre(self):
        arts = [{"name": "A", "wiki": {"en": "A", "fr": "A (groupe)"}}, {"name": "B", "wiki": {"en": "B (band)"}},
                {"name": "C", "wiki": {"fr": "C"}}, {"name": "D"}, {"name": "E"}]
        self.assertEqual(build.wiki_links(arts, "fr"), ["A (groupe)", ["en", "B (band)"], 1])  # 0 finaux retirés
        self.assertEqual(build.wiki_links(arts, "en"), [1, "B (band)", ["fr", 1]])
        # numéros alignés sur les artistes : un artiste sans article au milieu vaut 0
        self.assertEqual(build.wiki_links(arts[3:4] + arts[:1], "en"), [0, 1])

    def test_autre_langue_que_celles_du_site(self):
        f = lambda cc, *l: build.wiki_fallback({"country": cc}, {x: "T" for x in l})
        self.assertEqual(f("KR", "ja", "ko", "ru"), "ko")       # langue du pays plutôt qu'une autre non latine
        self.assertEqual(f("KR", "ko", "pt"), "pt")             # alphabet latin d'abord
        self.assertEqual(f("HU", "de", "hu", "pl"), "hu")       # langue du pays en alphabet latin avant tout
        self.assertEqual(f("ID", "de", "id", "jv"), "id")
        self.assertEqual(f("US", "ru"), "ru")                   # la seule
        arts = [{"name": "Eoddeonnal", "country": "KR", "wiki": {"ko": "어떤날"}}, {"name": "X", "country": "KR", "wiki": {"es": "X", "ko": "엑스"}}]
        self.assertEqual(build.wiki_links(arts, "fr"), [["ko", "어떤날"], ["es", 1]])  # une langue du site reste préférée
        # duo sans article commun : celui de chacun, langue toujours écrite
        duo = [{"name": "Miss Kittin & The Hacker", "country": "FR", "wiki": [{"en": "Miss Kittin", "fr": "Miss Kittin"}, {"en": "The Hacker"}]}]
        self.assertEqual(build.wiki_links(duo, "fr"), [[["fr", "Miss Kittin"], ["en", "The Hacker"]]])
        # régression : un des deux, ou les deux, sans aucun article (KeyError: None)
        duo[0]["wiki"] = [{"en": "Miss Kittin"}, {}]
        self.assertEqual(build.wiki_links(duo, "fr"), [[["en", "Miss Kittin"]]])
        duo[0]["wiki"] = [{}, {}]
        self.assertEqual(build.wiki_links(duo + arts[:1], "fr"), [0, ["ko", "어떤날"]])
        # langues de repli et langues des pays : codes sans doublon, aucune langue du site
        self.assertFalse(set(build.LATIN_WIKIS) & set(build.ui_languages()))

    def test_pas_dans_la_base_compacte(self):
        db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
        self.assertTrue(any("wiki" in a for a in db["artists"]))
        build.compact(db)  # retiré de assets/db.js (servi par langue) : sinon compact() refuserait ce champ inconnu


class BaseCompacte(unittest.TestCase):
    """compact() : ce que la page reçoit (assets/db.js). unpack() est testé dans le navigateur par check.py."""

    def test_champs_retires_et_codes(self):
        db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
        c = build.compact(db)
        K = {k: i for i, k in enumerate(build.ART_KEYS)}
        rows = c["artists"]
        self.assertTrue(all(isinstance(r, list) and len(r) <= len(K) for r in rows))  # tableaux, pas d'objets
        self.assertTrue(all(isinstance(x, (int, list)) for x in rows[0][K["sim"]]))
        self.assertTrue(all(len(r[K["type"]]) == 1 for r in rows if len(r) > K["type"] and r[K["type"]]))
        self.assertTrue(all(isinstance(i, int) for r in rows for i in r[K["subs"]]))
        self.assertTrue(all(isinstance(x, list) for r in rows for x in r[K["albums"]]))
        self.assertTrue(all(r and r[-1] is not None for r in rows))  # valeurs null finales retirées
        self.assertTrue(all(isinstance(i, int) for s in c["subgenres"] for i in s["artists"]))
        self.assertFalse({"mb", "verifiedAlbums", "withWomen", "families"} & set(c["stats"]))
        self.assertNotIn("i18n", c)

    def test_identifiant_deduit_du_nom(self):
        # identifiant omis quand il vaut slug(nom) ; gardé sinon (unpack() le recalcule à l'identique)
        db = {"artists": [{"id": "sigur-ros", "name": "Sigur Rós", "country": "IS", "comp": "fx", "albums": [], "subs": ["post-rock"], "sim": []},
                          {"id": "autre-id", "name": "Nom", "country": "FR", "comp": "", "albums": [{"t": "A", "y": 2000}], "subs": ["post-rock"], "sim": []}],
              "subgenres": [{"id": "post-rock", "artists": ["sigur-ros", "autre-id"]}], "charts": {"albums": []}, "stats": {}, "i18n": {}}
        c = build.compact(db)
        self.assertIsNone(c["artists"][0][0])
        self.assertEqual(c["artists"][1][0], "autre-id")
        self.assertEqual(c["artists"][1][4], [["A", 2000]])
        self.assertEqual(c["artists"][0][5], [0])


@unittest.skipUnless((ROOT / "data" / "db.json").exists(), "data/db.json absent : lancer build.py")
class Pages(unittest.TestCase):
    """Descriptions d'aperçu des pages (pages()) : elles suivent la base au lieu de chiffres ou de langues écrits en dur."""

    @classmethod
    def setUpClass(cls):
        cls.db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
        cls.desc = {p["route"]: p["desc"] for p in build.pages(cls.db)}

    def test_accueil_cite_chaque_langue(self):
        # régression : « In English and French » restait après l'ajout de l'espagnol
        for d in build.ui_languages().values():
            self.assertIn(d["_lang"]["name"], self.desc["#/"])

    def test_classement_sans_regle_perimee(self):
        # régression : « cited in at least two rankings », faux depuis le classement à 1 000 albums
        d = self.desc["#/ranking"]
        self.assertNotIn("at least two", d)
        self.assertIn(f"{len(self.db['charts']['albums']):,} albums", d)
        self.assertLessEqual(len(d), 220)


class Norm(unittest.TestCase):
    def test_noms_non_latins_distincts(self):
        # régression : hangul, chinois et symboles devenaient tous « » et se rattachaient entre eux
        self.assertEqual(build.norm("Sigur Rós"), "sigurros")
        self.assertEqual(build.norm("Simon & Garfunkel"), "simonandgarfunkel")
        keys = [build.norm(x) for x in ("들국화", "羅大佑", "( )", "†", "新しい日の誕生")]
        self.assertTrue(all(keys), keys)
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(build.norm("( )"), build.norm("()"))  # Sigur Rós, écrit des deux façons


if __name__ == "__main__":
    unittest.main()


class Version(unittest.TestCase):
    def test_version_depuis_git_describe(self):
        self.assertEqual(build.version_from_describe("v1.3.0-4-gb968bbf"), "1.3.4")
        self.assertEqual(build.version_from_describe("v2.0.0-0-g0123abc"), "2.0.0")
        self.assertIsNone(build.version_from_describe("b968bbf"))


class Composition(unittest.TestCase):
    def test_inconnu_n_est_pas_masculin(self):
        c = build.composition
        self.assertEqual(c("", {"type": "Person", "gender": "male"}), "m")
        self.assertEqual(c("", {"type": "Person", "gender": None}), "")
        self.assertEqual(c("", {"type": "Group"}), "")  # groupe : non vérifié tant que les seeds ne disent rien
        self.assertEqual(c("", {}), "")
        self.assertEqual(c("fx", {"type": "Person", "gender": "male"}), "fx")  # les seeds priment


class Proches(unittest.TestCase):
    def test_nom_avec_virgules_recolle(self):
        # régression : « > Emerson, Lake & Palmer, Yes » était lu comme trois noms inconnus et Yes
        seeds = ("# FAMILY Rock\n## Prog\nEmerson, Lake & Palmer | GB | m | Tarkus (1971)\nYes | GB | m | Fragile (1971)\n"
                 "Asia | GB | m | Asia (1982) > Emerson, Lake & Palmer, Yes, Inconnu\n")
        with Seeds(a=seeds) as ((_, _, artists, byname), _w):
            w = []
            self.assertEqual(build.seed_links(artists["asia"], byname, w.append), ["emerson-lake-palmer", "yes"])
            self.assertEqual(w, ["proche inconnu « Inconnu » pour Asia"])


class Fin(unittest.TestCase):
    """life_end() : année de décès ou de séparation."""

    def end(self, o={}, year=1970, **a):
        w = []
        a = {"name": "X", "mbid": "x", "type": "Group", "begin": 1960, "albums": [], **a}
        return build.life_end(a, {"x": year}, o, w.append), len(w)

    def test_fin_connue_ou_non(self):
        self.assertEqual(self.end(), (1970, 0))
        self.assertEqual(self.end(year=None), (None, 0))
        self.assertEqual(self.end(mbid=None), (None, 0))

    def test_incoherences(self):
        self.assertEqual(self.end(begin=1980), (None, 1))  # fin avant le début : ignorée
        tard = [{"t": "A", "y": 1997}]
        self.assertEqual(self.end(albums=tard), (1970, 1))
        self.assertEqual(self.end(albums=[{**tard[0], "k": "compil"}]), (1970, 0))
        self.assertEqual(self.end(albums=tard, type="Person"), (1970, 0))  # album posthume

    def test_correction(self):
        self.assertEqual(self.end({"end": 1971}, albums=[{"t": "A", "y": 1997}]), (1971, 0))
        self.assertEqual(self.end({"end": None}), (None, 0))


class FusionMusicBrainz(unittest.TestCase):
    """merge_mb() : données MusicBrainz ajoutées à un artiste des seeds."""

    def merge(self, line, m):
        with Seeds(a="# FAMILY Rock\n## Indie\n" + line + "\n") as ((_, _, artists, _), _w):
            a = next(iter(artists.values()))
        w = []
        build.merge_mb(a, m, {}, w.append)
        return a, w

    def test_nature_des_seeds_prime(self):
        # « [groupe] » écrit dans les seeds : MusicBrainz (homonyme) ne le change pas, le désaccord est signalé
        a, w = self.merge("Leukémia | HU | | Album (1993) [groupe]", {"mbid": "x", "type": "Person", "gender": "male"})
        self.assertEqual(a["type"], "Group")
        self.assertEqual(a["comp"], "")  # pas « homme » d'après le genre d'une personne homonyme
        self.assertEqual(len(w), 1)
        self.assertNotIn("seedType", a)  # champ de travail, absent de la base

    def test_homme_seulement_si_identification_sure(self):
        # v3 : le genre MusicBrainz ne fait « m » que si l'identifiant est sûr (album retrouvé, identifiant imposé, ou
        # discographie non interrogée et même pays) ; discographie interrogée sans album retrouvé : homonyme possible
        line = "Shy FX | GB | | Album (2000) [solo]"
        homme = {"mbid": "x", "type": "Person", "gender": "male", "country": "GB"}
        self.assertEqual(self.merge(line, homme)[0]["comp"], "m")
        self.assertEqual(self.merge(line, dict(homme, country="US"))[0]["comp"], "")
        self.assertEqual(self.merge(line, dict(homme, queried=True))[0]["comp"], "")
        self.assertEqual(self.merge(line, dict(homme, queried=True, albums={"Album": {"y": 2000}}))[0]["comp"], "m")
        with Seeds(a="# FAMILY Rock\n## Indie\n" + line + "\n") as ((_, _, artists, _), _w):
            a = next(iter(artists.values()))
        build.merge_mb(a, dict(homme, queried=True), {}, [].append, pinned=True)
        self.assertEqual(a["comp"], "m")

    def test_composition_d_apres_wikidata(self):
        # personne non vérifiée : « m » ou « f » d'après le sexe ou genre de Wikidata (P21) ; autre valeur : signalée
        a = lambda comp="", t="Person": {"name": "X", "comp": comp, "type": t}
        e = lambda *sex, human=True: {"sex": list(sex), "human": human}
        w = []
        self.assertEqual(build.wiki_composition(a(), e("Q6581097"), w.append), "m")
        self.assertEqual(build.wiki_composition(a(), e("Q6581072", "Q1052281"), w.append), "f")  # femme trans : f
        self.assertEqual(build.wiki_composition(a(), e("Q48270"), w.append), "")  # non binaire : à la main
        self.assertEqual(build.wiki_composition(a(), e("Q6581097", "Q6581072"), w.append), "")  # contradictoire
        self.assertEqual(build.wiki_composition(a(t="Group"), e("Q6581097"), w.append), "")  # un groupe n'a pas de sexe
        self.assertEqual(build.wiki_composition(a(), e("Q6581097", human=False), w.append), "")
        self.assertEqual(build.wiki_composition(a("f"), e("Q6581097"), w.append), "f")  # les seeds priment, écart signalé
        self.assertEqual(build.wiki_composition(a("nb"), e("Q48270"), w.append), "nb")  # déjà choisie : pas de signal
        self.assertEqual(len(w), 3)

    def test_nature_compatible_prend_le_detail_de_musicbrainz(self):
        a, w = self.merge("Chœur | BG | | Album (1975) [groupe]", {"mbid": "x", "type": "Choir"})
        self.assertEqual((a["type"], w), ("Choir", []))

    def test_nature_devinee_au_classement_n_est_qu_un_repli(self):
        # « * groupe » : nature devinée à l'ajout depuis un classement ; MusicBrainz la corrige sans avertissement
        a, w = self.merge("Kool G Rap | US | | * groupe", {"mbid": "x", "type": "Person", "gender": "male", "country": "US"})
        self.assertEqual((a["type"], a["comp"], w), ("Person", "m", []))
        a, w = self.merge("Kool G Rap | US | | * groupe", {})
        self.assertEqual(a["type"], "Group")  # non identifié : la nature des seeds reste
