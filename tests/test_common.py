"""Gabarit et style communs aux deux sites (scripts/common.py) : chaque site ne reçoit que ses passages, son code et ses textes."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "scripts"))
import common

read = lambda p: (ROOT / p).read_text(encoding="utf-8")


class Commun(unittest.TestCase):
    def test_passages_propres_a_un_site(self):
        text = "a\n<!--[main]-->\nb\n<!--[/main]-->\nc<!--[classical]--> d<!--[/classical]-->\n/*[main]*/e/*[/main]*/f\n"
        self.assertEqual(common.pick(text, False), "a\nb\nc\nef\n")
        self.assertEqual(common.pick(text, True), "a\nc d\nf\n")
        with self.assertRaises(AssertionError):
            common.pick("a <!--[main]--> b", False)

    def test_gabarit_de_chaque_site(self):
        main, classical = (common.pick(read("src/index.html"), x) for x in (False, True))
        # rien du site classique dans la page du site principal, sauf le lien qui y mène (menu « Paramètres »)
        liens = [f'<a class="btn solid" id="othersite" href="{to}"' for to in ("/classical/", "/")]
        self.assertEqual([x.count(a) for x, a in zip((main, classical), liens)], [1, 1])
        self.assertNotIn("classical", main.replace(liens[0], "").lower())
        self.assertIn('<html lang="__LANG__" class="classical">', classical)
        for own, other, ident in ((main, classical, 'id="rank"'), (main, classical, 'id="fComp"'), (classical, main, 'id="people"'), (classical, main, 'id="fEra"')):
            self.assertIn(ident, own)
            self.assertNotIn(ident, other)
        for ident in ("brand", "q", "menu", "rnd", "mapbtn", "settings", "setmenu", "side", "burger", "close", "fCountry", "tree", "reset", "main"):
            self.assertEqual([main.count(f'id="{ident}"'), classical.count(f'id="{ident}"')], [1, 1], ident)

    def test_textes_de_chaque_site(self):
        main, classical = common.ui_languages(), common.ui_languages(True)
        self.assertEqual(list(main), ["en", "es", "fr"])  # langue par défaut en tête
        self.assertEqual(list(main), list(classical))
        own = json.loads(read("src/i18n/classical/fr.json"))
        self.assertEqual({k: classical["fr"][k] for k in own}, own)
        self.assertEqual({k: v for k, v in classical["fr"].items() if k not in own}, {k: v for k, v in main["fr"].items() if k not in own})

    def test_code_de_chaque_site(self):
        main, classical = common.script(False), common.script(True)
        for code, own, other in ((main, "function artistPage(", "function composer("), (classical, "function composer(", "function artistPage(")):
            self.assertIn(own, code)
            self.assertNotIn(other, code)
            self.assertTrue(code.endswith("\nstart();\n"))


if __name__ == "__main__":
    unittest.main()
