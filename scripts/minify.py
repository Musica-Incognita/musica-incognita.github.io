"""Comments and superfluous spaces removed from the published CSS and JavaScript (the sources keep them): a third less to download.

Deliberately simple: no renaming, no rewriting. Strings, template literals and regular expressions are copied as they are; in JavaScript, line
breaks stay (a statement without a semicolon keeps its meaning). A comment that starts with “!” is kept (licence)."""
import re

CSS = re.compile(r"""(?P<keep>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|url\([^)]*\)|/\*!.*?\*/)|(?P<com>/\*.*?\*/)|(?P<sp>\s+)""", re.S)
# a “/” starts a regular expression after one of these signs or words, otherwise it is a division
BEFORE_REGEX = set("(,=:[!&|?{};+-*%~^<>")
WORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else", "do", "await", "yield", "instanceof"}
STRING = re.compile(r"""'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*\"""", re.S)
REGEX = re.compile(r"/(?![*/])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\n])+/[a-z]*")
WORD = re.compile(r"[\w$]+")


def css(text):
    out = CSS.sub(lambda m: m["keep"] or " ", text)
    parts = re.split(r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|url\([^)]*\)|/\*!.*?\*/)""", out, flags=re.S)
    # outside the strings: one space at most, none around { } ; , (never around “:”, “+” or “-”, which a space changes)
    parts[::2] = [re.sub(r" ?([{};,]) ?", r"\1", re.sub(r"\s+", " ", p)).replace(";}", "}") for p in parts[::2]]
    return "".join(parts).strip() + "\n"


def js(text):
    out, i, n, last = [], 0, len(text), ""  # last: last significant word or sign
    braces = []  # for each open brace: True if it is the “${” of a template literal

    def template(i):
        """Copies a template literal from i (after the backquote or the “}” of an expression) to its end or to the next “${”."""
        start = i
        while i < n:
            if text[i] == "\\":
                i += 2
            elif text[i] == "`":
                return text[start:i + 1], i + 1, False
            elif text.startswith("${", i):
                return text[start:i + 2], i + 2, True
            else:
                i += 1
        raise ValueError("template literal without an end")

    while i < n:
        c = text[i]
        if text.startswith("//", i):
            i = text.find("\n", i)
            i = n if i < 0 else i
        elif text.startswith("/*", i):
            end = text.index("*/", i) + 2
            out.append(text[i:end] if text.startswith("/*!", i) else "\n" if "\n" in text[i:end] else " ")
            i = end
        elif c in "'\"":
            m = STRING.match(text, i)
            if not m:
                raise ValueError("string without an end: " + text[i:i + 60])
            out.append(m[0])
            i, last = m.end(), "x"
        elif c == "`" or c == "}" and braces and braces[-1]:
            if c == "}":
                braces.pop()
            s, i, inside = template(i + 1)
            out.append(c + s)
            if inside:
                braces.append(True)
            last = "{" if inside else "x"
        elif c == "/" and (not last or last in BEFORE_REGEX or last in WORDS) and (m := REGEX.match(text, i)):
            out.append(m[0])
            i, last = m.end(), "x"
        elif m := WORD.match(text, i):
            out.append(m[0])
            i, last = m.end(), m[0]
        elif c in " \t":
            j = i
            while j < n and text[j] in " \t":
                j += 1
            out.append(" ")
            i = j
        else:
            if c == "{":
                braces.append(False)
            elif c == "}":
                braces.pop()
            out.append(c)
            if not c.isspace():
                last = c
            i += 1
    if braces:
        raise ValueError("unbalanced braces")
    return tidy(out)


def tidy(out):
    """Spaces at the ends of the lines and empty lines, outside the strings and the template literals (pieces longer than one sign)."""
    res = []
    for piece in out:
        if piece == " ":
            if res and res[-1] not in ("\n", " "):
                res.append(piece)
        elif piece == "\n":
            while res and res[-1] == " ":
                res.pop()
            if res and res[-1] != "\n":
                res.append(piece)
        else:
            res.append(piece)
    return "".join(res).strip() + "\n"
