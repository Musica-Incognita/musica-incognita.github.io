"""Documentation en deux langues : chaque document existe en anglais (la référence) et en français, avec la même structure :
docs/X.md et docs/fr/X.md (même arborescence), README et CHANGELOG à la racine (X.md et X.fr.md), et ses liens mènent à des fichiers et des titres qui existent. Les règles et les skills, lus par Claude, sont en anglais seulement."""
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SINGLE = {"LICENSE-DATA.md", "CLAUDE.md", "SKILL.md"}  # licence, règles, skills : anglais seulement
DOCS = [p for p in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), *(ROOT / ".claude").rglob("*.md")]]


def lines(p):
    """Lignes du document hors blocs de code."""
    return re.sub(r"^```.*?^```", "", p.read_text(encoding="utf-8"), flags=re.M | re.S).split("\n")


def shape(p):
    """Structure comparable : niveaux des titres, nombre de lignes de tableau, de puces, d'étapes et de blocs de code."""
    ls = lines(p)
    return {"titres": [len(m[1]) for x in ls if (m := re.match(r"(#+) ", x))],
            "tableaux": sum(x.startswith("|") for x in ls), "puces": sum(bool(re.match(r"\s*- ", x)) for x in ls),
            "étapes": sum(bool(re.match(r"\s*\d+\. ", x)) for x in ls), "code": p.read_text(encoding="utf-8").count("\n```")}


def anchors(p):
    """Ancres des titres, comme GitHub les calcule."""
    return {re.sub(r"[^\w\- ]", "", re.sub(r"^#+ ", "", x).lower()).replace(" ", "-") for x in lines(p) if x.startswith("#")}


def french(p):
    """Version française d'un document anglais."""
    return ROOT / "docs" / "fr" / p.relative_to(ROOT / "docs") if ROOT / "docs" in p.parents else p.with_name(p.stem + ".fr.md")


PAIRS = [(p, french(p)) for p in DOCS if p.name not in SINGLE and not p.name.endswith(".fr.md") and ROOT / "docs" / "fr" not in p.parents]


class DeuxLangues(unittest.TestCase):
    def test_chaque_document_dans_les_deux_langues(self):
        for pair in PAIRS:
            for p, other in (pair, pair[::-1]):
                self.assertTrue(p.exists(), f"{p.relative_to(ROOT)} manque")
                link = Path(os.path.relpath(other, p.parent)).as_posix()
                self.assertIn(f"]({link})", p.read_text(encoding="utf-8"), f"{p.relative_to(ROOT)} : lien vers l'autre langue")
        # pas de document français sans version anglaise, ni rangé hors de docs/fr/
        self.assertEqual(sorted({p for p in DOCS if p.name not in SINGLE} - {p for pair in PAIRS for p in pair}), [])

    def test_meme_structure(self):
        for p, fr in PAIRS:
            self.assertEqual(shape(p), shape(fr), p.relative_to(ROOT))

    def test_liens(self):
        for p in DOCS:
            for target in re.findall(r"\]\(([^)\s]+)\)", "\n".join(lines(p))):
                if re.match(r"https?:|mailto:", target):
                    continue
                name, _, anchor = target.partition("#")
                dest = p.parent / name if name else p
                self.assertTrue(dest.exists(), f"{p.relative_to(ROOT)} : {target}")
                if anchor:
                    self.assertIn(anchor, anchors(dest), f"{p.relative_to(ROOT)} : {target}")


if __name__ == "__main__":
    unittest.main()
