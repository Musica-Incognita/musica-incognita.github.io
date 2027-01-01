"""Comments removed from the published files (scripts/minify.py): what the code does must not change."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "scripts"))
import common
import minify


class Minify(unittest.TestCase):
    def js(self, source, expected):
        self.assertEqual(minify.js(source), expected + "\n", source)

    def test_comments_of_the_javascript(self):
        self.js("a(); // one\n/* two */ b(); /* three\n lines */\n\n  c();", "a();\nb();\nc();")
        self.js("/*! licence */\na();", "/*! licence */\na();")
        self.js("const x = a /* b */ + c;", "const x = a  + c;".replace("  ", " "))

    def test_strings_are_copied(self):
        for text in ("x = 'https://a.b/*c*/';", 'x = "// no \\" comment";', "x = '\\'//';", "x = `// a\n   /* b */  ${c('//', `/* ${d} */`)} // e`;"):
            self.js(text, text)
        self.js("x = `a ${b /* c */ + { d: 1 }.d} // e`; // f", "x = `a ${b + { d: 1 }.d} // e`;")

    def test_regular_expressions_and_divisions(self):
        for text in ("x = s.replace(/\\/\\*[/\"'`]/g, '');", "if (/['\"]/.test(s)) y = 1;", "z = a / b / c;", "z = (a + b) / 2;", "const f = s => /[`]/.test(s);", "return /\\/\\//.test(p);"):
            self.js(text + " // end", text)

    def test_line_breaks_kept(self):
        self.js("let a = b  // no semicolon\n  // another line\n[c].forEach(d)", "let a = b\n[c].forEach(d)")

    def test_style_sheet(self):
        self.assertEqual(minify.css("/* a */\n.b , .c > d {\n  color : red; /* e */\n  width:calc(1px + 2px);\n}\n"), ".b,.c > d{color : red;width:calc(1px + 2px)}\n")
        self.assertEqual(minify.css('a::after{content:" ; /* x */ "}b{background:url(a;b.svg)}'), 'a::after{content:" ; /* x */ "}b{background:url(a;b.svg)}\n')
        self.assertEqual(minify.css(".a :hover{x:y}.a:hover{x:y}"), ".a :hover{x:y}.a:hover{x:y}\n")

    def test_files_of_both_sites(self):
        for is_classical in (False, True):
            css, js = common.style(is_classical), common.script(is_classical)
            for source, small in ((css, minify.css(css)), (js, minify.js(js))):
                self.assertLess(len(small), .8 * len(source))
            self.assertNotIn("/*", minify.css(css))
            self.assertNotRegex(minify.js(js), r"(?m)^\s*//")
            # done again: nothing left to remove, nothing else read differently
            self.assertEqual(minify.js(minify.js(js)), minify.js(js))
            self.assertEqual(minify.css(minify.css(css)), minify.css(css))


if __name__ == "__main__":
    unittest.main()
