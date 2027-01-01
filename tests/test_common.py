"""Template and style shared by both sites (scripts/common.py): each site receives only its own passages, code and texts."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "scripts"))
import common

read = lambda p: (ROOT / p).read_text(encoding="utf-8")


class Common(unittest.TestCase):
    def test_passages_of_a_single_site(self):
        text = "a\n<!--[main]-->\nb\n<!--[/main]-->\nc<!--[classical]--> d<!--[/classical]-->\n/*[main]*/e/*[/main]*/f\n"
        self.assertEqual(common.pick(text, False), "a\nb\nc\nef\n")
        self.assertEqual(common.pick(text, True), "a\nc d\nf\n")
        with self.assertRaises(AssertionError):
            common.pick("a <!--[main]--> b", False)

    def test_template_of_each_site(self):
        main, classical = (common.pick(read("src/index.html"), x) for x in (False, True))
        # nothing of the classical site in the main site's page, except the link that leads to it (“Settings” menu)
        links = [f'<a class="btn solid" id="othersite" href="{to}"' for to in ("/classical/", "/")]
        self.assertEqual([x.count(a) for x, a in zip((main, classical), links)], [1, 1])
        self.assertNotIn("classical", main.replace(links[0], "").lower())
        self.assertIn('<html lang="__LANG__" class="classical">', classical)
        for own, other, ident in ((main, classical, 'id="rank"'), (main, classical, 'id="fComp"'), (classical, main, 'id="people"'), (classical, main, 'id="fEra"')):
            self.assertIn(ident, own)
            self.assertNotIn(ident, other)
        for ident in ("brand", "q", "menu", "rnd", "mapbtn", "settings", "setmenu", "side", "burger", "close", "fCountry", "tree", "reset", "main"):
            self.assertEqual([main.count(f'id="{ident}"'), classical.count(f'id="{ident}"')], [1, 1], ident)

    def test_texts_of_each_site(self):
        main, classical = common.ui_languages(), common.ui_languages(True)
        self.assertEqual(list(main), ["en", "es", "fr"])  # default language first
        self.assertEqual(list(main), list(classical))
        own = {k: common.french(v) for k, v in json.loads(read("src/i18n/classical/fr.json")).items()}
        self.assertEqual({k: classical["fr"][k] for k in own}, own)
        self.assertEqual({k: v for k, v in classical["fr"].items() if k not in own}, {k: v for k, v in main["fr"].items() if k not in own})

    def test_french_spaces(self):
        # regression: “:” alone at the start of a line on a narrow screen
        self.assertEqual(common.french("<b>Un choix :</b> « a » ; b ? 12:30"), "<b>Un choix\u00a0:</b> «\u00a0a\u00a0»\u00a0; b\u00a0? 12:30")
        self.assertEqual(common.french({"one": "x : y", "other": "z"}), {"one": "x\u00a0: y", "other": "z"})
        for is_classical in (False, True):
            for key, text in common.ui_languages(is_classical)["fr"].items():
                if key != "_lang":
                    self.assertNotRegex(json.dumps(text, ensure_ascii=False), " [:;?!»]|« ", key)

    def test_code_of_each_site(self):
        main, classical = common.script(False), common.script(True)
        for code, own, other in ((main, "function artistPage(", "function composer("), (classical, "function composer(", "function artistPage(")):
            self.assertIn(own, code)
            self.assertNotIn(other, code)
            self.assertTrue(code.endswith("\nstart();\n"))


if __name__ == "__main__":
    unittest.main()
