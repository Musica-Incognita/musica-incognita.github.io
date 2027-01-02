"""Tests of scripts/build.py (and of the tables of charts.py / og.py): reading the seeds, aggregate ranking, albums
shown, compact database. Run by check.py (also in CI) or on their own: python3 -m unittest discover -s tests"""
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
    """Test seeds in a temporary folder, in place of data/seeds/."""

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


class Tools(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(build.slug("The Beatles"), "the-beatles")
        self.assertEqual(build.slug("t.A.T.u."), "t-a-t-u")
        self.assertEqual(build.slug("Motörhead"), "motorhead")
        self.assertTrue(build.slug("坂本龍一").startswith("a-"))  # no Latin character: fallback id

    def test_norm(self):
        self.assertEqual(build.norm("Simon & Garfunkel"), build.norm("Simon and Garfunkel"))
        self.assertEqual(build.norm("Björk!"), "bjork")

    def test_parse_albums(self):
        w = []
        albums = build.parse_albums("Rising Force (1984); Live in Leningrad (1989, live); No year", w.append, "x")
        self.assertEqual(albums[0], {"t": "Rising Force", "y": 1984})
        self.assertEqual(albums[1]["k"], "live")
        self.assertEqual(albums[2]["y"], None)
        self.assertEqual(len(w), 1)  # album without a year reported

    def test_never_a_single(self):
        # “album”: studio, live, EP, compilation or soundtrack; a single is replaced by the record that contains it
        w = []
        build.parse_albums("On a Ragga Tip (1992, single)", w.append, "SL2")
        self.assertEqual(len(w), 1)
        self.assertIn("refused", w[0])
        artists = {"sl2": {"id": "sl2", "name": "SL2", "albums": [{"t": "On a Ragga Tip"}, {"t": "Ranked", "c": ["nme #1"]}]}}
        mb = {"sl2": {"albums": {"On a Ragga Tip": {"single": True}, "Ranked": {"single": True}}}}
        w = []
        build.single_warnings(artists, mb, w.append)
        self.assertEqual(len(w), 1)  # an album ranked by critics is not a single
        for f in sorted((build.ROOT / "data" / "seeds").glob("*.txt")):
            for n, row in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                self.assertNotRegex(row, r"(?i)\(\d{4},\s*single\)", f"{f.name}:{n}")

    def test_duplicate_album_title_reported(self):
        w = []
        build.parse_albums("Weezer (1994); Pinkerton (1996); Weezer (2001)", w.append, "Weezer")
        self.assertEqual(len(w), 1)
        self.assertIn("duplicate title", w[0])
        w = []
        build.parse_albums("Weezer (Blue Album) (1994); Weezer (Green Album) (2001)", w.append, "Weezer")
        self.assertEqual(w, [])

    def test_albums_shown(self):
        self.assertEqual([build.albums_for(n) for n in (None, 2, 3, 4, 6, 7)], [3, 1, 1, 2, 2, 3])


class RelatedArtists(unittest.TestCase):
    def test_every_subgenre_is_represented(self):
        # Ulver: ten closer black metal neighbours, then four from trip-hop -> three from trip-hop added, rank kept
        arts = {**{f"bm{i}": {"subs": ["black-metal"]} for i in range(12)}, **{f"th{i}": {"subs": ["trip-hop"]} for i in range(4)}}
        ulver, ranked = {"subs": ["black-metal", "trip-hop"]}, list(arts)
        ten = [f"bm{i}" for i in range(10)]
        self.assertEqual(build.pick_related(ulver, ranked, arts), ten + ["th0", "th1", "th2"])
        # a single subgenre: the first ten; subgenre too small: all its artists
        self.assertEqual(build.pick_related({"subs": ["black-metal"]}, ranked, arts), ten)
        self.assertEqual(build.pick_related({"subs": ["black-metal", "dub"]}, ranked, {**arts, "th3": {"subs": ["dub"]}}), ten + ["th3"])


    def test_band_and_members(self):
        # John and Paul have a page, not Stuart: the band and each of them, and the two of them; a band without a page is ignored
        arts = {i: {"id": i, "mbid": i[0]} for i in ("beatles", "john", "paul")}
        people = [{"mbid": m} for m in ("j", "p", "stuart")]
        self.assertEqual(build.band_links(arts, {"beatles": people, "quarrymen": people}),
                         {("beatles", "john"): "g", ("beatles", "paul"): "g", ("john", "paul"): "m"})
        # direction of the link: always (band, member), even when the member comes first in the alphabet
        self.assertEqual(build.band_links(arts, {"paul": [{"mbid": "j"}]}), {("paul", "john"): "g"})
        # members of two bands, one of which is a member of the other: band and member wins
        self.assertEqual(build.band_links(arts, {"beatles": people, "paul": [{"mbid": "j"}]}),
                         {("beatles", "john"): "g", ("beatles", "paul"): "g", ("paul", "john"): "g"})
        # touring musician ruled out by hand: no link with the band, nor with its members
        self.assertEqual(build.band_links(arts, {"beatles": people}, {"beatles": {"not_members": ["paul"]}}),
                         {("beatles", "john"): "g"})
        # member added by hand (two MusicBrainz pages), even if the band has no known member
        self.assertEqual(build.band_links(arts, {}, {"beatles": {"members": ["paul", "unknown"]}}), {("beatles", "paul"): "g"})
        # family ties: from Wikidata, plus “family”, minus “not_family”; a relative without a page is ignored
        self.assertEqual(build.family_links(arts, [["john", "paul", "sibling"], ["john", "julian", "parent"]],
                                            {"beatles": {"family": ["john"]}}), {("beatles", "john"): "p", ("john", "paul"): "p"})
        self.assertEqual(build.family_links(arts, [["john", "paul", "spouse"]]), {("john", "paul"): "c"})
        self.assertEqual(build.family_links(arts, [["john", "paul", "sibling"]], {"paul": {"not_family": ["john"]}}), {})
        # more than ten members: all kept, even beyond RELATED, and three other related artists
        ranked = [f"m{i}" for i in range(16)]
        self.assertEqual(build.pick_related({"subs": []}, ranked, {}, band=11), ranked[:14])

    def test_distance_in_time_and_country(self):
        f = lambda cc, *ys: {"countries": cc.split(","), "albums": [{"y": y} for y in ys]}
        slowdive = f("GB", 1991, 1993)
        self.assertEqual(build.era(slowdive), 1992)
        self.assertEqual(build.distance(slowdive, f("GB", 1990)), 0)   # less than 5 years: on a tie, the order of the seeds decides
        self.assertEqual(build.distance(slowdive, f("IE", 1991)), 2)   # another country: same as 10 years
        self.assertEqual(build.distance(slowdive, f("CA", 2017)), 7)
        self.assertLess(build.distance(slowdive, f("IE", 1991)), build.distance(slowdive, f("GB", 2017)))
        self.assertEqual(build.distance(slowdive, f("GB")), 3)         # no dated album: 15 years assumed
        both = f("IE,GB", 1991)
        self.assertEqual(build.distance(slowdive, both), 0)            # one country in common is enough


class ReadingSeeds(unittest.TestCase):
    def test_basic_reading(self):
        with Seeds(a=BASE) as ((families, subgenres, artists, _), warnings):
            self.assertEqual(warnings, [])
            self.assertEqual([f["id"] for f in families], ["rock"])
            self.assertEqual(families[0]["subs"], ["hard-rock", "glam-rock"])
            lz = artists["led-zeppelin"]
            self.assertEqual(lz["subs"], ["hard-rock", "glam-rock"])  # @ reference: second subgenre
            self.assertEqual(lz["seedSims"], ["Deep Purple"])
            self.assertEqual(lz["albums"][2]["k"], "live")
            glam = next(s for s in subgenres if s["id"] == "glam-rock")
            self.assertEqual(glam["picks"], {"led-zeppelin": 1})  # album highlighted in this subgenre
            self.assertEqual(artists["the-runaways"]["comp"], "f")

    def test_several_countries(self):
        seeds = "# FAMILY Rap\n## Rap | rap | | \nM.I.A. | GB, LK | f | Kala (2007)\nDrake | CA | m | Take Care (2011)\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertEqual(warnings, [])
            self.assertEqual([artists[i]["countries"] for i in ("m-i-a", "drake")], [["GB", "LK"], ["CA"]])
        for cell in ("GB, GB", "GB/LK", "GB,", "GBR"):
            with Seeds(a=seeds.replace("GB, LK", cell)) as (_, warnings):
                self.assertEqual(len(warnings), 1, cell)
                self.assertIn("a.txt:3", warnings[0])

    def test_types_and_artists_from_rankings(self):
        seeds = "# FAMILY Rock\n## Hard rock\nKiss | US | | * groupe\nBurial | GB | | Untrue (2007) [solo]\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertEqual(warnings, [])
            self.assertEqual((artists["kiss"]["type"], artists["kiss"]["albums"]), ("Group", []))
            self.assertEqual(artists["burial"]["type"], "Person")
            self.assertEqual(artists["burial"]["albums"][0]["t"], "Untrue")

    def test_duplicate_becomes_a_reference(self):
        seeds = BASE + "## Blues rock\nDeep Purple | GB | | In Rock (1970)\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertTrue(any("duplicate" in w for w in warnings))
            self.assertEqual(artists["deep-purple"]["subs"], ["hard-rock", "blues-rock"])
            self.assertEqual(len(artists["deep-purple"]["albums"]), 1)

    def test_duplicate_spelling_reported(self):
        seeds = BASE + "## Blues rock\nThe Deep Purple | GB | | Machine Head (1972)\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertEqual(len([w for w in warnings if "two spellings" in w]), 1)

    def test_o_with_stroke_is_not_dropped_from_a_spelling(self):
        # “MØ” without its Ø and “Them” without “The” would both be “m”
        seeds = BASE + "## Blues rock\nThem | GB | | Them Again (1966)\nMØ | DK | | Forever Neverland (2018)\n"
        with Seeds(a=seeds) as (_, warnings):
            self.assertEqual([w for w in warnings if "two spellings" in w], [])

    def test_errors_reported_with_the_line(self):
        seeds = "## Orphan\nX | GB | | A (2000)\n# FAMILY Rock\nY | GB | | B (2001)\n## Hard rock\nZ | GB | fm | C (2002)\n@Unknown\n"
        with Seeds(a=seeds) as ((_, subgenres, artists, _), warnings):
            text = "\n".join(warnings)
            self.assertIn("a.txt:1 subgenre before any “# FAMILY”", text)
            self.assertIn("a.txt:2 artist before any “## subgenre”", text)
            self.assertIn("a.txt:4 artist before any “## subgenre”", text)  # new family: a subgenre must be opened
            self.assertIn("unknown composition “fm”", text)
            self.assertIn("unknown reference “Unknown”", text)
            self.assertEqual(sorted(artists), ["z"])
            self.assertEqual([s["id"] for s in subgenres], ["hard-rock"])

    def test_subgenre_limited_to_its_file(self):
        with Seeds(a=BASE, b="Orphan | US | | D (2003)\n") as ((_, _, artists, _), warnings):
            self.assertNotIn("orphan", artists)
            self.assertTrue(any("b.txt:1" in w for w in warnings))

    def test_artist_id_without_latin_letter(self):
        # “!!!”: chosen id (ARTIST_IDS); any other name without a letter or a digit is reported
        seeds = "# FAMILY Punk\n## Dance-punk\n!!! | US | fx | Louden Up Now (2004)\n??? | US | | Album (2000)\n"
        with Seeds(a=seeds) as ((_, _, artists, _), warnings):
            self.assertIn("chk-chk-chk", artists)
            self.assertTrue(any("???”: fallback id" in w for w in warnings))

    def test_explicit_subgenre_id(self):
        seeds = "# FAMILY Rock\n## Rock psychédélique | psychedelic-rock | 1965-1972 | Fuzz.\nX | GB | | A (1967)\n" \
                "## Glam rock | 1971-1975 | Paillettes.\nY | GB | | B (1972)\n"
        with Seeds(a=seeds) as ((_, subgenres, _, _), warnings):
            self.assertEqual([(s["id"], s["era"], s["desc"]) for s in subgenres],
                             [("psychedelic-rock", "1965-1972", "Fuzz."), ("glam-rock", "1971-1975", "Paillettes.")])
            self.assertTrue(any("Glam rock" in w and "expected" in w for w in warnings))  # old form reported

    def test_explicit_family_id(self):
        # “# FAMILY Name | id”: English id, reused when the family is reopened by its name alone
        fams = "# FAMILY Électronique | electronic\n# FAMILY Rock\n"
        seeds = "# FAMILY Électronique\n## Techno\nJeff Mills | US | m | Waveform Transmission Vol. 1 (1992)\n" \
                "# FAMILY Électronique | other\n"
        with Seeds(a=fams, b=seeds) as ((fams, subgenres, _, _), warnings):
            self.assertEqual([f["id"] for f in fams], ["electronic", "rock"])  # without an id: derived from the name
            self.assertEqual(subgenres[0]["family"], "electronic")
            self.assertTrue(any("id “other”" in w for w in warnings))

    def test_subgenre_order_is_line_order(self):
        # order of a subgenre = order of its lines, “@” references included, even to an artist defined further on
        seeds = BASE + "## Glam rock\n@Suzi Quatro\nSweet | GB | m | Desolation Boulevard (1974)\n"
        more = "# FAMILY Pop\n## Pop 70s\nSuzi Quatro | US | f | Suzi Quatro (1973)\n"
        with Seeds(a=seeds, b=more) as ((_, subgenres, artists, _), warnings):
            glam = next(s for s in subgenres if s["id"] == "glam-rock")
            self.assertEqual(glam["artists"], ["the-runaways", "led-zeppelin", "suzi-quatro", "sweet"])
            self.assertEqual(artists["suzi-quatro"]["subs"], ["pop-70s", "glam-rock"])  # main subgenre: where the artist is defined
            self.assertEqual(warnings, [])

    def test_removed_directives_reported(self):
        with Seeds(a=BASE, z="# MOVE glam-rock -> Metal\n# ORDER Rock : glam-rock hard-rock\n") as ((fams, _, _, _), warnings):
            self.assertEqual(fams[0]["subs"], ["hard-rock", "glam-rock"])  # ignored: order of the blocks
            self.assertEqual(sum("directive removed" in w for w in warnings), 2)


class TidyData(unittest.TestCase):
    """Files of data/ kept by hand: nothing stale, nothing left lying about."""

    def test_corrections_by_artist(self):
        o = json.loads((build.ROOT / "data" / "overrides.json").read_text(encoding="utf-8"),
                       object_pairs_hook=lambda p: self.assertEqual(len(p), len(dict(p)), "duplicate key") or dict(p))
        ids = set()
        for f in sorted((build.ROOT / "data" / "seeds").glob("*.txt")):
            for n, row in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if row[:1] not in ("", "#"):
                    self.assertNotIn("’", row, f"{f.name}:{n}: straight apostrophe")
                    self.assertEqual(row, row.rstrip(), f"{f.name}:{n}: space at the end of the line")
                    if "|" in row:
                        name = row.split("|")[0].strip()
                        ids.add(build.ARTIST_IDS.get(name) or build.slug(name))
        self.assertEqual(list(o), sorted(o))
        for k, v in o.items():
            self.assertIn("note", v, k)
            cited = {k}.union(*(v.get(c, []) for c in ("members", "not_members", "family", "not_family")))
            self.assertEqual(cited - ids, set(), f"{k}: unknown page")

    def test_ranking_corrections_are_useful(self):
        credits = {e["artist"].replace("’", "'") for e in build.load_json(build.CACHE / "charts.json", [])}
        self.assertEqual([k for k in build.CHART_ARTIST_ALIASES if k not in credits], [])

    def test_corrected_titles_join_one_album(self):
        # a title that a ranking writes in another way (“Dirty Sprite 2”, “DS2”): one album, never two on the artist's page
        entries = build.load_json(build.CACHE / "charts.json", [])
        credits = {e["album"].replace("’", "'") for e in entries}
        self.assertEqual([k for k in build.ALBUM_TITLES if k not in credits], [])
        _, _, artists, _ = build.parse_seeds(lambda w: None)
        old, build.REPORTS = build.REPORTS, Path(tempfile.mkdtemp())
        self.addCleanup(lambda: (shutil.rmtree(build.REPORTS), setattr(build, "REPORTS", old)))
        build.aggregate_charts(artists)
        titles = [x["t"] for a in artists.values() for x in a["albums"]]
        self.assertEqual([v for v in build.ALBUM_TITLES.values() if v not in titles], [])
        self.assertEqual([k for k, v in build.ALBUM_TITLES.items() if k in titles and k != "Vol. 1"], [])


class Rankings(unittest.TestCase):
    """aggregate_charts() and trim_albums() on a small ranking file."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = build.CACHE, build.REPORTS
        build.CACHE, build.REPORTS = self.tmp, self.tmp

    def tearDown(self):
        build.CACHE, build.REPORTS = self.old
        shutil.rmtree(self.tmp)

    def run_rankings(self, seeds, entries):
        (self.tmp / "charts.json").write_text(json.dumps(entries), encoding="utf-8")
        with Seeds(a=seeds) as ((_, subgenres, artists, _), _w):
            charts = build.aggregate_charts(artists)
        return charts, artists, subgenres

    @staticmethod
    def e(lst, pos, artist, album, y=None):
        return {"list": lst, "pos": pos, "artist": artist, "album": album, "y": y, "key": None, "an": build.norm(artist)}

    def test_ranking_rules(self):
        seeds = ("# FAMILY Rock\n## Hard rock\nLed Zeppelin | GB | | Led Zeppelin IV (1971)\n"
                 "Deep Purple | GB | | Machine Head (1972)\nQueen | GB | | A Night at the Opera (1975)\n")
        e = self.e
        entries = [e("rs-500", 5, "Led Zeppelin", "Led Zeppelin IV"), e("nme-500", 9, "Led Zeppelin", "Led Zeppelin IV"),
                   e("rs-500", 40, "Deep Purple", "Machine Head"), e("paste-300", 60, "Deep Purple", "Machine Head"),
                   e("rs-500", 50, "Queen", "A Night at the Opera"),                      # a general ranking
                   e("rs-metal", 2, "Queen", "A Night at the Opera"),                    # + a genre one: weight 1.5
                   e("nme-500", 100, "Unknown", "Missing album"), e("paste-300", 100, "Unknown", "Missing album")]
        charts, artists, _ = self.run_rankings(seeds, entries)
        ranked = [(g["t"], g["r"]) for g in charts["albums"]]
        self.assertEqual(ranked[0], ("Led Zeppelin IV", 1))
        self.assertIn(("Machine Head", 2), ranked)
        self.assertEqual(ranked[-1], ("A Night at the Opera", 3))  # total weight < 2: after the albums of weight 2
        self.assertEqual(len(ranked), 3)  # “Missing album”: artist without a page, reported but left out of the ranking
        self.assertIn("Unknown", (self.tmp / "charts-missing-artists.tsv").read_text(encoding="utf-8"))
        _, b, _ = self.run_rankings("# FAMILY Rock\n## Pop\nThe Beatles | GB | | Help! (1965)\n",
                                          [e("rs-500", 1, "The Beatles", "Hard Day’s Night", 1964)])
        self.assertEqual(b["the-beatles"]["albums"][1]["t"], "A Hard Day's Night")  # apostrophe and title corrected
        lz = artists["led-zeppelin"]["albums"][0]
        self.assertEqual(sorted(lz["c"]), ["nme-500 #9", "rs-500 #5"])  # badges put on the page

    def test_national_list_limited_to_major_artists(self):
        # rs-indonesia: page required for an artist ranked 20th or better, or cited for 2 albums; the others are ignored, without
        # giving their album to a namesake from another country, unless they already have their page
        e = self.e
        seeds = "# FAMILY Pop\n## Pop\nGigi | ET | f | Gigi (2001)\nBubi Chen | ID | m | Kedamaian (1990)\n"
        entries = [e("rs-indonesia", 20, "Twentieth", "A"), e("rs-indonesia", 21, "Twenty-first", "B"),
                   e("rs-indonesia", 30, "Two times", "C"), e("rs-indonesia", 90, "Two times", "D"),
                   e("rs-indonesia", 46, "Gigi", "Dunia"), e("rs-indonesia", 63, "Bubi Chen", "Fabulous 5"),
                   e("rs-500", 400, "Far", "E")]
        charts, artists, _ = self.run_rankings(seeds, entries)
        missing = {l.split("\t")[0] for l in (self.tmp / "charts-missing-artists.tsv").read_text(encoding="utf-8").splitlines()}
        self.assertEqual(missing, {"Twentieth", "Two times", "Far"})
        self.assertEqual([x["t"] for x in artists["gigi"]["albums"]], ["Gigi"])
        self.assertEqual([x["t"] for x in artists["bubi-chen"]["albums"]], ["Kedamaian", "Fabulous 5"])
        self.assertEqual(next(l["n"] for l in charts["lists"] if l["id"] == "rs-indonesia"), 6)  # size of the whole list

    def test_list_limited_to_several_countries(self):
        # rs-latin-rock: 25th or better; a page from one of the list's countries keeps its album, a namesake from elsewhere does not
        e = self.e
        seeds = "# FAMILY Pop\n## Pop\nZoé | MX | m | Zoé (2001)\nPorter | GB | m | Night (1990)\n"
        entries = [e("rs-latin-rock", 25, "Last", "A"), e("rs-latin-rock", 26, "Trop loin", "B"),
                   e("rs-latin-rock", 40, "Zoé", "Memo Rex"), e("rs-latin-rock", 41, "Porter", "Atemahawke")]
        _, artists, _ = self.run_rankings(seeds, entries)
        missing = {l.split("\t")[0] for l in (self.tmp / "charts-missing-artists.tsv").read_text(encoding="utf-8").splitlines()}
        self.assertEqual(missing, {"Last"})
        self.assertEqual([x["t"] for x in artists["zoe"]["albums"]], ["Zoé", "Memo Rex"])
        self.assertEqual([x["t"] for x in artists["porter"]["albums"]], ["Night"])

    def test_subgenre_too_big(self):
        # rule since 4.3.6: 25 artists at most per subgenre (check.py fails otherwise)
        subs = [{"name": "Juste", "artists": ["x"] * 25}, {"name": "Trop", "artists": ["x"] * 26}]
        self.assertEqual(build.crowded(subs), ["Trop (26)"])

    def test_subgenre_too_small(self):
        # rule since 4.0.0: at least 5 artists per subgenre (check.py fails otherwise)
        subs = [{"name": "Juste", "artists": ["x"] * 5}, {"name": "Trop peu", "artists": ["x"] * 4}]
        self.assertEqual(build.sparse(subs), ["Trop peu (4)"])

    def test_family_too_big(self):
        # rule since 4.3.8: 48 subgenres at most per family (check.py fails otherwise)
        fams = [{"name": n, "subs": ["x"] * k} for n, k in (("Juste", 48), ("Trop", 49))]
        self.assertEqual(build.crowded_families(fams), ["Trop (49)"])

    def test_family_too_small(self):
        # rule since 4.3.8: at least 10 subgenres and 100 artists per family, an artist of two subgenres counting once
        fams, subs = [], []
        for name, n_subs, n_arts in (("Juste", 10, 100), ("Peu de genres", 9, 100), ("Peu de monde", 10, 99)):
            fams.append({"id": name, "name": name, "subs": ["x"] * n_subs})
            subs += [{"family": name, "artists": [f"a{i}" for i in range(n_arts)]}, {"family": name, "artists": ["a0", "a1"]}]
        self.assertEqual(build.sparse_families(fams, subs), ["Peu de genres (9, 100)", "Peu de monde (10, 99)"])

    def test_light_albums_last_cut_at_the_hundred(self):
        e = self.e
        # 249 albums cited once (positions 1 to 249) and one album cited twice, far down: 250 albums, 200 kept
        entries = [e("rs-500", p, f"Artist {p}", f"Album {p}") for p in range(1, 250)]
        entries += [e("rs-500", 400, "Double", "Two times"), e("nme-500", 400, "Double", "Two times")]
        names = [f"Artist {p}" for p in range(1, 250)] + ["Double"]
        charts, _, _ = self.run_rankings("# FAMILY Rock\n## Hard rock\n" + "".join(f"{n} | GB | | Y (1970)\n" for n in names), entries)
        albums = charts["albums"]
        self.assertEqual(len(albums), 200)  # last hundred complete
        self.assertEqual((albums[0]["t"], albums[0]["r"]), ("Two times", 1))  # weight 2 first, despite its average
        self.assertEqual([g["t"] for g in albums[1:3]], ["Album 1", "Album 2"])  # then by position

    def test_every_ranked_album_has_an_artist(self):
        # regression: “Saturday Night Fever” ranked twice (Bee Gees, Various Artists), and compilations without an artist
        e = self.e
        entries = [e("rs-500", 163, "Various Artists", "Saturday Night Fever", 1977), e("best-sellers", 10, "Bee Gees", "Saturday Night Fever", 1977),
                   e("pitchfork-1970s", 34, "Various Artists", "Saturday Night Fever", 1977),
                   e("best-sellers", 14, "Various artists", "Dirty Dancing", 1987), e("rs-500", 497, "Various Artists", "The Indestructible Beat of Soweto", 1985)]
        charts, artists, _ = self.run_rankings("# FAMILY Rock\n## Disco\nBee Gees | GB | m | Saturday Night Fever (1977, BO)\n", entries)
        self.assertEqual([(g["a"], g["t"], g["y"]) for g in charts["albums"]], [("bee-gees", "Saturday Night Fever", 1977)])
        self.assertEqual(artists["bee-gees"]["albums"][0]["c"], ["best-sellers #10", "pitchfork-1970s #34", "rs-500 #163"])
        self.assertEqual((self.tmp / "charts-missing-artists.tsv").read_text(encoding="utf-8"), "")

    def test_ties(self):
        seeds = "# FAMILY Rock\n## Hard rock\nA | GB | | X (1970)\nB | GB | | Y (1971)\n"
        e = self.e
        charts, _, _ = self.run_rankings(seeds, [e("rs-500", 20, "A", "X"), e("nme-500", 30, "A", "X"),
                                               e("rs-500", 30, "B", "Y"), e("nme-500", 20, "B", "Y")])
        self.assertEqual([g["r"] for g in charts["albums"]], [1, 1])  # tie

    def test_artist_album_swap_only_for_nme(self):
        # regression: “Hollie Cook – Twice” (MOJO) attached to the group Twice, artist and album taken as swapped
        seeds = ("# FAMILY Rock\n## Hard rock\nTwice | KR | | Fancy (2019)\n"
                 "Eric B. & Rakim | US | | Paid in Full (1987)\n")
        e = self.e
        charts, artists, _ = self.run_rankings(seeds, [e("mojo-reggae", 31, "Hollie Cook", "Twice", 2014),
                                                     e("nme-500", 185, "Paid in Full", "Eric B & Rakim")])
        self.assertFalse(any("c" in a for a in artists["twice"]["albums"]))
        self.assertEqual(artists["eric-b-rakim"]["albums"][0]["c"], ["nme-500 #185"])  # NME really does swap its columns

    def test_ranked_album_without_year(self):
        # regression: a ranked album without a year got “y: null”, which the compact database leaves out (unpack ≠ db.json)
        charts, artists, _ = self.run_rankings("# FAMILY Rock\n## Hard rock\nX | MX | | Y (1970)\n",
                                             [self.e("rs-latin-rock", 36, "X", "Undated")])
        added = [x for x in artists["x"]["albums"] if x["t"] == "Undated"]
        self.assertEqual(len(added), 1)
        self.assertNotIn("y", added[0])

    def test_albums_with_same_title_are_distinct(self):
        # Weezer: the Blue Album (1994) is ranked, not the Green Album (2001), even when listed first
        seeds = "# FAMILY Rock\n## Power pop\nWeezer | US | m | Weezer (Green Album) (2001); Weezer (Blue Album) (1994)\n"
        e = self.e
        charts, artists, _ = self.run_rankings(seeds, [e("rs-500", 294, "Weezer", "Weezer (The Blue Album)", 1994),
                                                     e("nme-500", 250, "Weezer", "Weezer", 1994)])
        self.assertEqual([(g["t"], g["y"]) for g in charts["albums"]], [("Weezer (Blue Album)", 1994)])
        green, blue = artists["weezer"]["albums"]
        self.assertNotIn("c", green)
        self.assertEqual(sorted(blue["c"]), ["nme-500 #250", "rs-500 #294"])

    def test_limit_keeps_albums_of_the_aggregate_ranking(self):
        titles = [f"Album {i}" for i in range(1, 9)]
        seeds = "# FAMILY Rock\n## Art rock\nDavid Bowie | GB | | " + "; ".join(f"{t} ({1970 + i})" for i, t in enumerate(titles)) + "\n"
        entries = [self.e(lst, 10 + i, "David Bowie", t) for i, t in enumerate(titles) for lst in ("rs-500", "nme-500")]
        charts, artists, subgenres = self.run_rankings(seeds, entries)
        build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS)
        self.assertEqual(len(artists["david-bowie"]["albums"]), 8)  # beyond MAX_ALBUMS: all kept

    def test_limit_depends_on_the_discography(self):
        seeds = "# FAMILY Rock\n## Art rock\nX | GB | | A (1970); B (1971); C (1972); D (1973)\n"
        charts, artists, subgenres = self.run_rankings(seeds, [])
        artists["x"]["disc"] = 3
        build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS)
        self.assertEqual([a["t"] for a in artists["x"]["albums"]], ["A"])  # small discography: 1 album

    def test_album_kept_despite_ranked_albums(self):
        seeds = "# FAMILY Pop\n## Pop\nCéline | CA | f | D'eux (1995); B (1996); C (1997)\n"
        e = self.e
        entries = [e("best-sellers", i, "Céline", t) for i, t in enumerate("BCE", 1)]
        for keep, titles in (({}, ["B", "C", "E"]), ({"celine": ["D'eux"]}, ["D'eux", "B", "C", "E"])):
            charts, artists, subgenres = self.run_rankings(seeds, entries)
            build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS, keep)
            self.assertEqual([a["t"] for a in artists["celine"]["albums"]], titles)
        warned = []
        build.trim_albums(artists, subgenres, charts, build.MAX_ALBUMS, {"celine": ["Missing"]}, warned.append)
        self.assertEqual(len(warned), 1)


class Tables(unittest.TestCase):
    def test_ranking_tables_are_consistent(self):
        import charts
        self.assertEqual(set(charts.EXPECTED), set(build.CHARTS))
        for k, c in build.CHARTS.items():  # each list: name, label, address, size; weight 1 or 0.5
            self.assertLessEqual({"id", "name", "short", "url", "size"}, set(c), k)
            self.assertIn(c.get("weight", 1), (1, .5), k)
            self.assertIn(len({"country", "keep_top", "keep_albums"} & set(c)), (0, 3), k)  # all or nothing
        self.assertLessEqual(set(build.CHART_ARTIST_ALIASES.values()) & set(build.CHART_ARTIST_ALIASES), set())  # no chain
        self.assertNotIn("Wikipédia", build.publishers())



class Wikipedia(unittest.TestCase):
    """Wikipedia articles: choice of the Wikidata item (wiki_item) and links served by language (wiki_links)."""

    def test_single_item(self):
        self.assertEqual(build.wiki_item({"name": "X"}, [{"q": "Q1", "wiki": {"en": "X"}, "year": 1990}], [].append)["wiki"], {"en": "X"})
        self.assertIsNone(build.wiki_item({"name": "X"}, [], [].append))

    def test_several_items_decided_by_the_year(self):
        # Wikidata mistake: Neil Young's MBID is also on the item of the physicist Thomas Young
        items = [{"q": "Q633", "wiki": {"en": "Neil Young"}, "year": 1945},
                 {"q": "Q25820", "wiki": {"en": "Thomas Young (scientist)"}, "year": 1773}]
        warns = []
        self.assertEqual(build.wiki_item({"name": "Neil Young", "begin": 1945}, items, warns.append)["wiki"], {"en": "Neil Young"})
        self.assertEqual(warns, [])
        # unknown year, or two plausible items: no link, reported
        self.assertIsNone(build.wiki_item({"name": "Neil Young"}, items, warns.append))
        items[1]["year"] = 1946
        self.assertIsNone(build.wiki_item({"name": "Neil Young", "begin": 1945}, items, warns.append))
        self.assertEqual(len(warns), 2)

    def test_chosen_language_else_english_else_other(self):
        arts = [{"name": "A", "wiki": {"en": "A", "fr": "A (groupe)"}}, {"name": "B", "wiki": {"en": "B (band)"}},
                {"name": "C", "wiki": {"fr": "C"}}, {"name": "D"}, {"name": "E"}]
        self.assertEqual(build.wiki_links(arts, "fr"), ["A (groupe)", ["en", "B (band)"], 1])  # trailing 0s removed
        self.assertEqual(build.wiki_links(arts, "en"), [1, "B (band)", ["fr", 1]])
        # numbers aligned with the artists: an artist without an article in the middle is worth 0
        self.assertEqual(build.wiki_links(arts[3:4] + arts[:1], "en"), [0, 1])

    def test_language_outside_the_site(self):
        f = lambda cc, *l: build.wiki_fallback({"countries": [cc]}, {x: "T" for x in l})
        self.assertEqual(f("KR", "ja", "ko", "ru"), "ko")       # the country's language rather than another non-Latin one
        self.assertEqual(f("KR", "ko", "pt"), "pt")             # Latin alphabet first
        self.assertEqual(f("HU", "de", "hu", "pl"), "hu")       # the country's language in the Latin alphabet before anything else
        self.assertEqual(f("ID", "de", "id", "jv"), "id")
        self.assertEqual(f("US", "ru"), "ru")                   # the only one
        arts = [{"name": "Eoddeonnal", "countries": ["KR"], "wiki": {"ko": "어떤날"}}, {"name": "X", "countries": ["KR"], "wiki": {"es": "X", "ko": "엑스"}}]
        self.assertEqual(build.wiki_links(arts, "fr"), [["ko", "어떤날"], ["es", 1]])  # a language of the site is still preferred
        # duo without a shared article: each one's own, language always written
        duo = [{"name": "Miss Kittin & The Hacker", "countries": ["FR"], "wiki": [{"en": "Miss Kittin", "fr": "Miss Kittin"}, {"en": "The Hacker"}]}]
        self.assertEqual(build.wiki_links(duo, "fr"), [[["fr", "Miss Kittin"], ["en", "The Hacker"]]])
        # regression: one of the two, or both, without any article (KeyError: None)
        duo[0]["wiki"] = [{"en": "Miss Kittin"}, {}]
        self.assertEqual(build.wiki_links(duo, "fr"), [[["en", "Miss Kittin"]]])
        duo[0]["wiki"] = [{}, {}]
        self.assertEqual(build.wiki_links(duo + arts[:1], "fr"), [0, ["ko", "어떤날"]])
        # fallback languages and countries' languages: codes without duplicates, none of the site's languages
        self.assertFalse(set(build.LATIN_WIKIS) & set(build.ui_languages()))

    def test_not_in_the_compact_database(self):
        db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
        self.assertTrue(any("wiki" in a for a in db["artists"]))
        build.compact(db)  # removed from assets/db.js (served by language): otherwise compact() would refuse this unknown field


class CompactDatabase(unittest.TestCase):
    """compact(): what the page receives (assets/db.js). unpack() is tested in the browser by check.py."""

    def test_removed_fields_and_codes(self):
        db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
        c = build.compact(db)
        K = {k: i for i, k in enumerate(build.ART_KEYS)}
        rows = c["artists"]
        self.assertTrue(all(isinstance(r, list) and len(r) <= len(K) for r in rows))  # arrays, no objects
        self.assertTrue(all(isinstance(x, (int, list)) for x in rows[0][K["sim"]]))
        self.assertTrue(all(len(r[K["type"]]) == 1 for r in rows if len(r) > K["type"] and r[K["type"]]))
        self.assertTrue(all(isinstance(i, int) for r in rows for i in r[K["subs"]]))
        self.assertTrue(all(isinstance(x, list) for r in rows for x in r[K["albums"]]))
        self.assertTrue(all(r and r[-1] is not None for r in rows))  # trailing null values removed
        self.assertTrue(all(isinstance(i, int) for s in c["subgenres"] for i in s["artists"]))
        # ranking: references to the albums of the artist pages, with the rank only on a tie
        for i, (g, (a, k, *r)) in enumerate(zip(db["charts"]["albums"], c["charts"]["albums"], strict=True)):
            self.assertEqual((db["artists"][a]["id"], db["artists"][a]["albums"][k]["t"], *(r or [i + 1])), (g["a"], g["t"], g["r"]))
        self.assertFalse({"mb", "verifiedAlbums", "withWomen", "families"} & set(c["stats"]))
        self.assertNotIn("i18n", c)

    def test_id_derived_from_the_name(self):
        # id left out when it equals slug(name); kept otherwise (unpack() computes it again identically)
        db = {"artists": [{"id": "sigur-ros", "name": "Sigur Rós", "countries": ["IS"], "comp": "fx", "albums": [], "subs": ["post-rock"], "sim": []},
                          {"id": "other-id", "name": "Nom", "countries": ["FR", "BE"], "comp": "", "albums": [{"t": "A", "y": 2000}], "subs": ["post-rock"], "sim": []}],
              "subgenres": [{"id": "post-rock", "artists": ["sigur-ros", "other-id"]}], "charts": {"albums": []}, "stats": {}, "i18n": {}}
        c = build.compact(db)
        self.assertIsNone(c["artists"][0][0])
        self.assertEqual(c["artists"][1][0], "other-id")
        self.assertEqual(c["artists"][1][4], [["A", 2000]])
        self.assertEqual(c["artists"][0][5], [0])


class Lineage(unittest.TestCase):
    """read_lineage(): genealogy of the subgenres (data/lineage.txt)."""

    def read(self, text, warn=lambda m: None):
        return build.read_lineage(text, [{"id": x} for x in ("blues-rock", "hard-rock", "doom")], [{"id": "rock"}, {"id": "metal"}], warn)

    def test_parents_in_order_and_starting_points(self):
        got = self.read("# note\nblues-rock <\nhard-rock < blues-rock\ndoom < hard-rock, blues-rock\nrock <\nmetal < rock\n")
        self.assertEqual(got, {"blues-rock": [], "hard-rock": ["blues-rock"], "doom": ["hard-rock", "blues-rock"], "rock": [], "metal": ["rock"]})

    def test_mistakes_stop_the_build(self):
        for text in ("doom < unknown", "unknown < doom", "doom", "doom <\ndoom <", "doom < hard-rock, hard-rock", "doom < metal", "metal < doom", "*metal <",
                     "doom < doom", "doom < hard-rock\nhard-rock < blues-rock\nblues-rock < doom"):
            with self.subTest(text=text), self.assertRaises(SystemExit):
                self.read(text)

    def test_traditional_music(self):
        text, subs, fams, seen = "*fado <\nindie < fado\neurope < europe:trad\neurope:trad <\n", [{"id": "fado", "family": "europe"}, {"id": "indie", "family": "europe"}], [{"id": "europe"}], []
        self.assertEqual(build.read_traditions(text, subs), {"europe": {"fado"}})
        self.assertEqual(build.read_lineage(text, subs, fams, seen.append), {"fado": [], "indie": ["fado"], "europe": ["europe:trad"], "europe:trad": []})
        build.read_lineage("*fado <\nindie <\neurope <", subs, fams, seen.append)
        self.assertEqual(seen, ["missing from data/lineage.txt: europe:trad"])
        # classical music: a parent for a subgenre as for a family, never a child
        self.assertEqual(build.read_lineage("indie < classical\nfado <\neurope < classical", subs, fams, seen.append)["europe"], ["classical"])
        with self.assertRaises(SystemExit):
            build.read_lineage("classical < fado", subs, fams, seen.append)
        with self.assertRaises(SystemExit):  # second box without a traditional subgenre
            build.read_lineage(text.replace("*", ""), subs, fams, seen.append)

    def test_missing_line_reported(self):
        seen = []
        self.read("doom <\nhard-rock <\nrock <\nmetal <", seen.append)
        self.assertEqual(seen, ["missing from data/lineage.txt: blues-rock"])


@unittest.skipUnless((ROOT / "data" / "db.json").exists(), "data/db.json missing: run build.py")
class Pages(unittest.TestCase):
    """Preview descriptions of the pages (pages()): they follow the database instead of hard-coded figures or languages."""

    @classmethod
    def setUpClass(cls):
        cls.db = json.loads((ROOT / "data" / "db.json").read_text(encoding="utf-8"))
        cls.desc = {p["route"]: p["desc"] for p in build.pages(cls.db)}

    def test_home_page_names_every_language(self):
        # regression: “In English and French” remained after Spanish was added
        for d in build.ui_languages().values():
            self.assertIn(d["_lang"]["name"], self.desc["#/"])

    def test_ranking_without_stale_rule(self):
        # regression: “cited in at least two rankings”, false since the ranking of 1,000 albums
        d = self.desc["#/ranking"]
        self.assertNotIn("at least two", d)
        self.assertIn(f"{len(self.db['charts']['albums']):,} albums", d)
        self.assertLessEqual(len(d), 220)


class Norm(unittest.TestCase):
    def test_non_latin_names_are_distinct(self):
        # regression: hangul, Chinese and symbols all became “” and were attached to one another
        self.assertEqual(build.norm("Sigur Rós"), "sigurros")
        self.assertEqual(build.norm("Simon & Garfunkel"), "simonandgarfunkel")
        keys = [build.norm(x) for x in ("들국화", "羅大佑", "( )", "†", "新しい日の誕生")]
        self.assertTrue(all(keys), keys)
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(build.norm("( )"), build.norm("()"))  # Sigur Rós, written both ways


if __name__ == "__main__":
    unittest.main()


class Version(unittest.TestCase):
    def test_version_from_git_describe(self):
        self.assertEqual(build.version_from_describe("v1.3.0-4-gb968bbf"), "1.3.4")
        self.assertEqual(build.version_from_describe("v2.0.0-0-g0123abc"), "2.0.0")
        self.assertIsNone(build.version_from_describe("b968bbf"))


class Composition(unittest.TestCase):
    def test_unknown_is_not_male(self):
        c = build.composition
        self.assertEqual(c("", {"type": "Person", "gender": "male"}), "m")
        self.assertEqual(c("", {"type": "Person", "gender": None}), "")
        self.assertEqual(c("", {"type": "Group"}), "")  # band: not verified as long as the seeds say nothing
        self.assertEqual(c("", {}), "")
        self.assertEqual(c("fx", {"type": "Person", "gender": "male"}), "fx")  # the seeds win


class Related(unittest.TestCase):
    def test_name_with_commas_joined_again(self):
        # regression: “> Emerson, Lake & Palmer, Yes” was read as three unknown names and Yes
        seeds = ("# FAMILY Rock\n## Prog\nEmerson, Lake & Palmer | GB | m | Tarkus (1971)\nYes | GB | m | Fragile (1971)\n"
                 "Asia | GB | m | Asia (1982) > Emerson, Lake & Palmer, Yes, Unknown\n")
        with Seeds(a=seeds) as ((_, _, artists, byname), _w):
            w = []
            self.assertEqual(build.seed_links(artists["asia"], byname, w.append), ["emerson-lake-palmer", "yes"])
            self.assertEqual(w, ["unknown related artist “Unknown” for Asia"])


class LifeEnd(unittest.TestCase):
    """life_end(): year of death or of the split."""

    def end(self, o={}, year=1970, **a):
        w = []
        a = {"name": "X", "mbid": "x", "type": "Group", "begin": 1960, "albums": [], **a}
        return build.life_end(a, {"x": year}, o, w.append), len(w)

    def test_end_known_or_not(self):
        self.assertEqual(self.end(), (1970, 0))
        self.assertEqual(self.end(year=None), (None, 0))
        self.assertEqual(self.end(mbid=None), (None, 0))

    def test_inconsistencies(self):
        self.assertEqual(self.end(begin=1980), (None, 1))  # end before the start: ignored
        late = [{"t": "A", "y": 1997}]
        self.assertEqual(self.end(albums=late), (1970, 1))
        self.assertEqual(self.end(albums=[{**late[0], "k": "compil"}]), (1970, 0))
        self.assertEqual(self.end(albums=late, type="Person"), (1970, 0))  # posthumous album

    def test_override(self):
        self.assertEqual(self.end({"end": 1971}, albums=[{"t": "A", "y": 1997}]), (1971, 0))
        self.assertEqual(self.end({"end": None}), (None, 0))


class MusicBrainzMerge(unittest.TestCase):
    """merge_mb(): MusicBrainz data added to an artist of the seeds."""

    def merge(self, line, m):
        with Seeds(a="# FAMILY Rock\n## Indie\n" + line + "\n") as ((_, _, artists, _), _w):
            a = next(iter(artists.values()))
        w = []
        build.merge_mb(a, m, {}, w.append)
        return a, w

    def test_seeds_type_wins(self):
        # “[groupe]” written in the seeds: MusicBrainz (a namesake) does not change it, the disagreement is reported
        a, w = self.merge("Leukémia | HU | | Album (1993) [groupe]", {"mbid": "x", "type": "Person", "gender": "male"})
        self.assertEqual(a["type"], "Group")
        self.assertEqual(a["comp"], "")  # not “male” from the gender of a person with the same name
        self.assertEqual(len(w), 1)
        self.assertNotIn("seedType", a)  # working field, absent from the database

    def test_male_only_if_identification_is_certain(self):
        # v3: the MusicBrainz gender gives “m” only if the identification is certain (album found, id imposed, or
        # discography not queried and same country); discography queried without finding the album: possible namesake
        line = "Shy FX | GB | | Album (2000) [solo]"
        man = {"mbid": "x", "type": "Person", "gender": "male", "country": "GB"}
        self.assertEqual(self.merge(line, man)[0]["comp"], "m")
        self.assertEqual(self.merge(line, dict(man, country="US"))[0]["comp"], "")
        self.assertEqual(self.merge(line, dict(man, queried=True))[0]["comp"], "")
        self.assertEqual(self.merge(line, dict(man, queried=True, albums={"Album": {"y": 2000}}))[0]["comp"], "m")
        with Seeds(a="# FAMILY Rock\n## Indie\n" + line + "\n") as ((_, _, artists, _), _w):
            a = next(iter(artists.values()))
        build.merge_mb(a, dict(man, queried=True), {}, [].append, pinned=True)
        self.assertEqual(a["comp"], "m")

    def test_composition_from_wikidata(self):
        # unverified person: “m” or “f” from Wikidata's sex or gender (P21); any other value: reported
        a = lambda comp="", t="Person": {"name": "X", "comp": comp, "type": t}
        e = lambda *sex, human=True: {"sex": list(sex), "human": human}
        w = []
        self.assertEqual(build.wiki_composition(a(), e("Q6581097"), w.append), "m")
        self.assertEqual(build.wiki_composition(a(), e("Q6581072", "Q1052281"), w.append), "f")  # trans woman: f
        self.assertEqual(build.wiki_composition(a(), e("Q48270"), w.append), "")  # non-binary: by hand
        self.assertEqual(build.wiki_composition(a(), e("Q6581097", "Q6581072"), w.append), "")  # contradictory
        self.assertEqual(build.wiki_composition(a(t="Group"), e("Q6581097"), w.append), "")  # a band has no gender
        self.assertEqual(build.wiki_composition(a(), e("Q6581097", human=False), w.append), "")
        self.assertEqual(build.wiki_composition(a("f"), e("Q6581097"), w.append), "f")  # the seeds win, difference reported
        self.assertEqual(build.wiki_composition(a("nb"), e("Q48270"), w.append), "nb")  # already chosen: not reported
        self.assertEqual(len(w), 3)

    def test_compatible_type_takes_the_musicbrainz_detail(self):
        a, w = self.merge("Chœur | BG | | Album (1975) [groupe]", {"mbid": "x", "type": "Choir"})
        self.assertEqual((a["type"], w), ("Choir", []))

    def test_type_guessed_from_a_ranking_is_only_a_fallback(self):
        # “* groupe”: type guessed when added from a ranking; MusicBrainz corrects it without a warning
        a, w = self.merge("Kool G Rap | US | | * groupe", {"mbid": "x", "type": "Person", "gender": "male", "country": "US"})
        self.assertEqual((a["type"], a["comp"], w), ("Person", "m", []))
        a, w = self.merge("Kool G Rap | US | | * groupe", {})
        self.assertEqual(a["type"], "Group")  # not identified: the seeds' type stays
