"""Classical site (scripts/classical.py): reading the seeds and building."""
import sys
import unittest
import unittest.mock
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import classical  # noqa: E402
import classical_titles  # noqa: E402

COMP = classical.parse_composers("Wolfgang Amadeus Mozart | AT | m | 1756 | 1791\nSteve Reich | US | m | 1936 |")
HEAD = "# FAMILY Chœur & sacré | choral-sacred\n## Messes | masses | classical | Texte.\n"
WORK = "Wolfgang Amadeus Mozart | Requiem | K. 626 | 1791 | 50 | +\n"


def parse(text):
    return classical.parse_seeds([("x.txt", HEAD + text)], COMP)


class Seeds(unittest.TestCase):
    def test_complete_work(self):
        fams, subs, works = parse(WORK + "- Karl Böhm, Wiener Philharmoniker | Deutsche Grammophon | 1971\n- Charles Mackerras | Linn | 2003 | period, version: Levin\n~ Levin (1991) | Texte.\n")
        self.assertEqual((fams[0]["id"], subs[0]["era"], works[0]["start"], works[0]["min"]), ("choral-sacred", "classical", 1, 50))
        self.assertEqual(works[0]["recs"][0], {"p": ["Karl Böhm", "Wiener Philharmoniker"], "l": "Deutsche Grammophon", "y": 1971})
        self.assertEqual((works[0]["recs"][1]["period"], works[0]["recs"][1]["v"]), (1, "Levin"))

    def test_place_kept_in_the_name(self):
        r = classical.parse_recording("- David Willcocks, Choir of King's College, Cambridge, London Symphony Orchestra | Argo | 1962", "x")
        self.assertEqual(r["p"], ["David Willcocks", "Choir of King's College, Cambridge", "London Symphony Orchestra"])

    def test_errors_reported_with_the_line(self):
        for text, why in (("Inconnu | Titre | | 1800 | 10 |\n", "missing from"), (WORK, "no recording"), (WORK + "- Böhm | DG\n", "badly written recording"),
                          (WORK + "- Böhm | DG | 1971 | stéréo\n", "unknown option"), (WORK + "- Böhm | DG | 1971 | version: Maunder\n~ Levin (1991) | T.\n", "not described"),
                          ("Wolfgang Amadeus Mozart | Requiem | K. 626 | vers 1791 | 50 |\n", "badly written work")):
            with self.assertRaisesRegex(classical.SeedError, r"x\.txt:\d+: .*" + why):
                parse(text)

    def test_approximate_dates(self):
        c = classical.parse_composers("Josquin des Prez | FR | m | c1450 | 1521")["Josquin des Prez"]
        self.assertEqual((c["born"], c["bca"], c["died"], "dca" in c), (1450, 1, 1521, False))
        w = parse("Wolfgang Amadeus Mozart | Requiem | | c1791 | 50 |\n- Böhm | DG | 1971\n")[2][0]
        self.assertEqual((w["y"], w["ca"]), (1791, 1))

    def test_limit_per_composer(self):
        one = {"composer": "steve-reich"}
        self.assertEqual(classical.check_composers([one] * 10, COMP), [])
        self.assertEqual(classical.check_composers([one] * 12, COMP), ["Steve Reich (12)"])
        with self.assertRaisesRegex(classical.SeedError, "more than 12"):
            classical.check_composers([one] * 13, COMP)

    def test_generic_titles(self):
        for fr, en, es in (("Symphonie n° 9 « Du Nouveau Monde »", "Symphony No. 9 “From the New World”", "Sinfonía n.º 9 «Del Nuevo Mundo»"),
                           ("Concerto pour piano en ut dièse mineur", "Piano Concerto in C-sharp minor", "Concierto para piano en do sostenido menor"),
                           ("Messe en si mineur", "Mass in B minor", "Misa en si menor"), ("Symphonie fantastique", None, None), ("Symphonie n° 1 « Inconnue »", None, None)):
            self.assertEqual((classical_titles.translate(fr, "en"), classical_titles.translate(fr, "es")), (en, es))

    def test_short_names(self):
        c = [{"name": n} for n in ("Joseph Haydn", "Michael Haydn", "Franz Liszt", "Ruth Crawford Seeger")]
        classical.short_names(c)
        self.assertEqual([x["short"] for x in c], ["Joseph Haydn", "Michael Haydn", "Liszt", "Crawford Seeger"])

    def test_initials(self):
        for name, want in (("Wolfgang Amadeus Mozart", "W.A. Mozart"), ("Ludwig van Beethoven", "L. van Beethoven"), ("Jean-Baptiste Lully", "J.-B. Lully"),
                           ("Giovanni Pierluigi da Palestrina", "G.P. da Palestrina"), ("Élisabeth Jacquet de La Guerre", "É. Jacquet de La Guerre"), ("Manuel de Falla", "M. de Falla"),
                           ("Joseph Bologne de Saint-George", "J. Bologne de Saint-George"), ("Kassia", "Kassia"), ("Hildegard von Bingen", "Hildegard von Bingen"),
                           ("Josquin des Prez", "Josquin des Prez"), ("Comtessa de Dia", "Comtessa de Dia")):
            self.assertEqual(classical.initials(name), want)

    def test_ids(self):
        self.assertEqual([classical.slug(s) for s in ("Antonín Dvořák", "L'Orfeo", "Œuvre n° 1", "Fazıl Say")], ["antonin-dvorak", "l-orfeo", "oeuvre-n-1", "fazil-say"])


class Movements(unittest.TestCase):
    """Movements of the timeline."""
    COMP = classical.parse_composers("Léonin | FR | m | c1150 | c1201\nPérotin | FR | m | c1160 | c1230\nArvo Pärt | EE | m | 1935\nA | FR | m | 1200 | 1240\nB | FR | m | 1200 | 1240\nC | FR | m | 1200 | 1240")

    def test_movement(self):
        m = classical.parse_movements("# note\n## Nom | id | medieval | 1160-1250 | Texte.\nLéonin\n+ Pérotin\n## B | b | contemporary | 1976- | Texte.\nArvo Pärt", self.COMP)
        self.assertEqual(m[0], {"id": "id", "name": "Nom", "era": "medieval", "from": 1160, "to": 1250, "desc": "Texte.", "composers": ["leonin"], "more": ["perotin"]})
        self.assertIsNone(m[1]["to"])

    def test_errors(self):
        head = "## Nom | id | medieval | 1160-1250 | Texte.\n"
        for text in (head, head + "Inconnu", head + "Léonin, Léonin", head + "Léonin, Pérotin, A, B, C", head + "Arvo Pärt", "Léonin", "## Nom | id | medieval | 1250-1160 | Texte.\nLéonin",
                     "## Nom | id | gothic | 1160-1250 | Texte.\nLéonin", "## A | a | contemporary | 1976- | T.\nArvo Pärt\n" + head + "Léonin"):
            with self.assertRaises(classical.SeedError, msg=text):
                classical.parse_movements(text, self.COMP)


class Database(unittest.TestCase):
    """The real database: built without errors, translated, consistent."""
    @classmethod
    def setUpClass(cls):
        cls.db, cls.i18n = classical.build_db()
        seeds = classical.DATA / "seeds"
        files = [(p.name, p.read_text("utf-8")) for p in sorted(seeds.glob("0[1-9]_*.txt"))]
        cls.keys = {w["key"] for w in classical.parse_seeds(files, classical.parse_composers((seeds / "00_composers.txt").read_text("utf-8")))[2]}

    def test_no_leftover_translations(self):
        ids = {w["id"] for w in self.db["works"]}
        for c in ("en", "es"):
            self.assertLessEqual(set(self.i18n[c]["works"]), ids)
            raw = classical.load_i18n()[0][c]
            self.assertEqual(set(raw["movements"]), {m["id"] for m in self.db["movements"]})
            self.assertLessEqual(set(raw["works"]), self.keys, "translated title missing from the seeds")

    def test_dates_are_possible(self):
        comp = {c["id"]: c for c in self.db["composers"]}
        for w in self.db["works"]:
            c = comp[w["composer"]]
            self.assertTrue(c["born"] + 10 < w["y"] <= (c["died"] or 2100), w["id"])
            for r in w["recs"]:
                self.assertTrue(max(w["y"], 1900) <= r["y"] <= date.today().year, w["id"])

    def test_one_starter_work_per_repertoire(self):
        for s in self.db["repertoires"]:
            self.assertTrue(any(w["start"] for w in self.db["works"] if w["sub"] == s["id"]), s["id"])

    def test_approximate_year_in_the_preview(self):
        desc = {path: d for path, _, d in classical.routes(self.db, self.i18n["en"])}
        for w in self.db["works"]:
            self.assertIn(f"(c. {w['y']})" if w.get("ca") else f"({w['y']})", desc[f"work/{w['id']}"])


class Recordings(unittest.TestCase):
    def test_failure_on_the_second_search(self):
        # the first search finds nothing, the second fails: “network”, not “not found”
        import classical_recordings as cr
        answers = iter([[], None])
        with unittest.mock.patch.object(cr, "search", lambda q, cache: next(answers)):
            got = cr.check({}, {"y": 1990}, {"short": "Tallis"}, ["Stile Antico"], ["Spem in alium"], {})
        self.assertEqual(got[0], "network")

    def test_confirmed_by_hand_still_in_the_seeds(self):
        # a label or a year corrected in the seeds has to be confirmed again
        import classical_recordings as cr
        db = classical.build_db()[0]
        comp, perf = {c["id"]: c["name"] for c in db["composers"]}, {p["id"]: p["name"] for p in db["performers"]}
        seeds = {(comp[w["composer"]], w["title"], ", ".join(perf[p] for p in r["p"]), r["l"], str(r["y"])) for w in db["works"] for r in w["recs"]}
        self.assertEqual(cr.confirmed() - seeds, set())


if __name__ == "__main__":
    unittest.main()
