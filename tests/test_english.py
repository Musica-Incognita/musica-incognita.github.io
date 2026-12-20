"""The code is in English: file names, comments, docstrings, messages of the scripts, names of functions, classes and
variables. French stays in the content: seeds, notes of data/, translations, documentation in French (docs/fr/, *.fr.md)."""
import ast
import io
import re
import subprocess
import tokenize
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# common French words that are not English words (“plus”, “on”, “main” or “des” in a name would be ambiguous)
WORDS = set("""alors au aucun aucune aussi autre autres aux avant avec ce ces cette chaque chez comme dans depuis dont du elle est
et être fait il ils jamais la le les leur leurs mais même ne ou où par pas pour quand que qui sans selon ses si son sont sous sur
toujours tous tout toute toutes très un une vers""".split())
# never an English word: a single one is enough in a message
SURE = set("aucun aucune aussi avec cette chaque construit dans depuis fichier fichiers manquant parce pour puis quand toujours toutes trouvé une".split())
# in a name, a single one of these words is enough: article, linking word, or usual noun of this code
NAMES = WORDS - {"est", "il", "ou", "si", "son", "sur", "un"} | set("""adresse adresses affiche artiste artistes attendu bandeau
bouton carte champ chiffres choix classement classements colonne couleur couleurs de des droite ecart erreur famille familles
fermer fiche fichier filtre filtres fond gauche genre hauteur langue langues largeur ligne lignes liste nom noms ouvrir pays
recherche requete sous taille texte titre titres trouve vide fichiers lien liens puce puces tableau tableaux""".split()) - {"genre"}
CONTENT = ("docs/fr/", "data/", "src/i18n/", "src/static/")  # French allowed, or files without code
BILINGUAL = {"catalogue.py", "classical_recordings.py", "classical_titles.py", "og.py"}  # strings shown in French, French titles
QUOTED = re.compile(r"“[^”]*”|«[^»]*»|`[^`]*`|\"[^\"\n]*\"")  # an example from the data or the site may be in French


def french(text):
    """The French words of a text in English; a single one proves nothing (title, name, code)."""
    found = {w for w in re.findall(r"(?<![\w'’/.-])[a-zà-ÿ]+(?![\w'’/.-])", QUOTED.sub(" ", text)) if w in WORDS}
    return sorted(found) if len(found) > 1 else []


def french_name(name):
    parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", name)
    return any(p.lower() in NAMES for p in parts)


def python_texts(source, strings):
    """(line, text) of each comment, docstring and, if strings, each string."""
    docs = [b.body[0].value for b in ast.walk(ast.parse(source))
            if isinstance(b, (ast.Module, ast.ClassDef, ast.FunctionDef)) and b.body
            and isinstance(b.body[0], ast.Expr) and isinstance(b.body[0].value, ast.Constant)]
    yield from ((d.lineno, d.value) for d in docs if isinstance(d.value, str))
    comments = [(t.start[0], t.string) for t in tokenize.generate_tokens(io.StringIO(source).readline) if t.type == tokenize.COMMENT]
    yield from comments
    if strings:
        yield from ((n.lineno, n.value) for n in ast.walk(ast.parse(source))
                    if isinstance(n, ast.Constant) and isinstance(n.value, str) and n not in docs)


def messages(source):
    """(line, text) of each string shown to the person who runs a script or a test: print(), warn(), sys.exit(), error raised."""
    calls = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call) and (
        getattr(n.func, "id", getattr(n.func, "attr", "")) in ("print", "warn", "exit") or getattr(n.func, "id", "").endswith(("Error", "Exit")))]
    yield from ((s.lineno, s.value) for c in calls for a in c.args for s in ast.walk(a) if isinstance(s, ast.Constant) and isinstance(s.value, str))


def python_names(source, keys):
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            yield n.lineno, n.name
        elif isinstance(n, ast.arg):
            yield n.lineno, n.arg
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            yield n.lineno, n.id
        elif isinstance(n, ast.keyword) and n.arg:
            yield n.value.lineno, n.arg
        elif keys and isinstance(n, ast.Dict):  # keys written as names: {"headings": …}
            yield from ((k.lineno, k.value) for k in n.keys if isinstance(k, ast.Constant) and isinstance(k.value, str) and re.fullmatch(r"[a-z_]+", k.value))


def other_texts(path, source):
    """(line, text) of each comment of a file that is not in Python."""
    if path.suffix in (".js", ".css", ".html"):
        pattern = r"/\*[\s\S]*?\*/|<!--[\s\S]*?-->|(?:^|(?<=[\s;{}),]))//.*$"
    elif path.suffix == ".bat":
        pattern = r"^\s*(?:rem|echo) .*$"
    else:
        pattern = r"(?:^|(?<=\s))#.*$|^\s*(?:- )?name: .*$|^\s*echo .*$"
    for m in re.finditer(pattern, source, re.M):
        yield source.count("\n", 0, m.start()) + 1, m[0]


class English(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        cls.files = [f for f in out.splitlines() if not f.startswith(CONTENT) and (ROOT / f).exists()]

    def test_detection(self):
        self.assertTrue(french("la base est compacte (voir compact())"))
        self.assertEqual(french("“Le Mans” is the name on the list, and `pour` or « dans la base » are quoted"), [])
        self.assertTrue(french_name("test_lien_vers_le_site") and french_name("ChoixArtiste") and french_name("largeur"))
        self.assertFalse(any(map(french_name, ("test_one_file_per_resource", "main", "genres", "is_classical", "TRIES"))))

    def test_comments_and_messages(self):
        for f in self.files:
            path = ROOT / f
            if path.suffix in (".py", ".js", ".css", ".html", ".yml", ".sh", ".bat") or path.name in (".gitignore", ".gitattributes", "requirements.txt"):
                source = path.read_text(encoding="utf-8")
                strings = f.startswith("scripts/") and path.name not in BILINGUAL
                texts = python_texts(source, strings) if path.suffix == ".py" else other_texts(path, source)
                for line, text in texts:
                    self.assertEqual(french(text), [], f"{f}:{line}: {text.strip()[:100]}")

    def test_a_single_french_word_in_a_message(self):
        for f in self.files:
            if f.endswith(".py"):
                for line, text in messages((ROOT / f).read_text(encoding="utf-8")):
                    found = SURE & set(re.findall(r"[a-zà-ÿ]+", QUOTED.sub(" ", text)))
                    self.assertEqual(found, set(), f"{f}:{line}: {text.strip()[:100]}")

    def test_names(self):
        for f in self.files:
            self.assertFalse(french_name(Path(f).stem.removesuffix(".fr")), f)
            if f.endswith(".py"):
                for line, name in python_names((ROOT / f).read_text(encoding="utf-8"), Path(f).name not in BILINGUAL):
                    self.assertFalse(french_name(name), f"{f}:{line}: {name}")


if __name__ == "__main__":
    unittest.main()
