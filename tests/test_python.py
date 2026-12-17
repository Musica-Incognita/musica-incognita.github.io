"""Les scripts doivent se lancer avec Python 3.10 ou plus récent (README, serve.sh, serve.bat). Seule une syntaxe de f-string
réservée à Python 3.12 a déjà posé problème : elle est cherchée ici, la version installée pouvant être plus récente."""
import io
import sys
import token
import tokenize
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [*(ROOT / "scripts").glob("*.py"), *(ROOT / "tests").rglob("*.py"), *(ROOT / "classical" / "tests").rglob("*.py")]


def new_fstrings(text):
    """Lignes où une f-string contient, entre accolades, son propre guillemet ou une barre oblique inverse (Python 3.12 seulement)."""
    out, stack = [], []
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type in (token.STRING, token.FSTRING_START):
            quote = t.string.lstrip("rRbBfFuU")
            if any(quote.startswith(q[0]) if len(q) == 1 else q in quote for q in stack) or stack and "\\" in t.string:
                out.append(t.start[0])
        if t.type == token.FSTRING_START:
            stack.append(t.string.lstrip("rRbBfFuU"))
        elif t.type == token.FSTRING_END:
            stack.pop()
    return out


class Compatibilite(unittest.TestCase):
    @unittest.skipIf(sys.version_info < (3, 12), "une version plus ancienne refuse d'elle-même cette syntaxe")
    def test_fstrings_lisibles_avant_python_3_12(self):
        self.assertEqual(new_fstrings("f'{x[\'a\']}'".replace("\\", "")), [1])
        self.assertEqual(new_fstrings("f'{x[\"a\"]}' + 'b'"), [])
        for f in FILES:
            with self.subTest(fichier=f.name):
                self.assertEqual(new_fstrings(f.read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()
