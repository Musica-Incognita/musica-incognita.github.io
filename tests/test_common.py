"""Gabarit et style communs aux deux sites (scripts/common.py) : chaque site ne reçoit que ses passages, et tous ses textes existent."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "scripts"))
import common

LANGS = ("en", "es", "fr")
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
        self.assertNotIn("classical", main.lower())
        self.assertIn('<html lang="__LANG__" class="classical">', classical)
        for own, other, ident in ((main, classical, 'id="rank"'), (main, classical, 'id="fComp"'), (classical, main, 'id="people"'), (classical, main, 'id="fEra"')):
            self.assertIn(ident, own)
            self.assertNotIn(ident, other)
        for ident in ("brand", "q", "menu", "rnd", "mapbtn", "settings", "setmenu", "side", "burger", "close", "fCountry", "tree", "reset", "main"):
            self.assertEqual([main.count(f'id="{ident}"'), classical.count(f'id="{ident}"')], [1, 1], ident)

    def test_textes_du_site_classique(self):
        code = common.pick(read("src/index.html"), True) + common.script(True)
        asked = set(re.findall(r'data-i18n(?:-[a-z-]+)?="([\w.]+)"', code)) | set(re.findall(r"\bT\('([a-zA-Z0-9_.]+)'[,)]", code))
        asked |= {k for pair in re.findall(r"\bT\([^()']*\? '([\w.]+)' : '([\w.]+)'", code) for k in pair}  # T(condition ? 'a' : 'b')
        for c in LANGS:
            with self.subTest(langue=c):
                texts = {**json.loads(read(f"src/i18n/{c}.json")), **json.loads(read(f"classical/src/i18n/{c}.json"))}
                self.assertEqual(sorted(asked - set(texts)), [])
        # textes propres au site classique : tous utilisés (clé écrite dans le code, ou son préfixe : T('era.' + e)), tous différents
        main, own = json.loads(read("src/i18n/fr.json")), json.loads(read("classical/src/i18n/fr.json"))
        def used(k):
            p = re.escape(k.split(".")[0])
            return re.search(rf"""['"`]{re.escape(k)}['"`]""", code) or "." in k and re.search(rf"""['"`]{p}(?:\.\w*_)?\.?['"`]""", code)
        self.assertEqual([k for k in own if not used(k) and k != "locale"], [])
        self.assertEqual([k for k in own if main.get(k) == own[k] and all(json.loads(read(f"src/i18n/{c}.json"))[k] == json.loads(read(f"classical/src/i18n/{c}.json"))[k] for c in LANGS)], [])

    def test_code_de_chaque_site(self):
        main, classical = common.script(False), common.script(True)
        for code, own, other in ((main, "function artistPage(", "function composer("), (classical, "function composer(", "function artistPage(")):
            self.assertIn(own, code)
            self.assertNotIn(other, code)
            self.assertTrue(code.endswith("\nstart();\n"))


if __name__ == "__main__":
    unittest.main()
