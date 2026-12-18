"""The scripts must start with Python 3.10 or later (README, serve.sh, serve.bat). Only an f-string syntax
reserved for Python 3.12 has ever been a problem: it is searched for here, as the installed version may be more recent."""
import io
import sys
import token
import tokenize
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [*(ROOT / "scripts").glob("*.py"), *(ROOT / "tests").rglob("*.py")]


def new_fstrings(text):
    """Lines where an f-string contains, between braces, its own quote mark or a backslash (Python 3.12 only)."""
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


class Compatibility(unittest.TestCase):
    @unittest.skipIf(sys.version_info < (3, 12), "an older version refuses this syntax by itself")
    def test_fstrings_readable_before_python_3_12(self):
        self.assertEqual(new_fstrings("f'{x[\'a\']}'".replace("\\", "")), [1])
        self.assertEqual(new_fstrings("f'{x[\"a\"]}' + 'b'"), [])
        for f in FILES:
            with self.subTest(fichier=f.name):
                self.assertEqual(new_fstrings(f.read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()
