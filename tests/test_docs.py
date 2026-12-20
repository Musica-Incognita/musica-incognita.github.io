"""Documentation in two languages: every document exists in English (the reference) and in French, with the same structure:
docs/X.md and docs/fr/X.md (same tree), README and CHANGELOG at the root (X.md and X.fr.md), and its links lead to files
and headings that exist. The rules and the skills, read by Claude, are in English only."""
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SINGLE = {"LICENSE-DATA.md", "CLAUDE.md", "SKILL.md"}  # licence, rules, skills: English only
DOCS = [p for p in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), *(ROOT / ".claude").rglob("*.md")]]


def lines(p):
    """Lines of the document outside code blocks."""
    return re.sub(r"^```.*?^```", "", p.read_text(encoding="utf-8"), flags=re.M | re.S).split("\n")


def shape(p):
    """Comparable structure: heading levels, number of table rows, bullets, steps and code blocks."""
    ls = lines(p)
    return {"headings": [len(m[1]) for x in ls if (m := re.match(r"(#+) ", x))],
            "tables": sum(x.startswith("|") for x in ls), "bullets": sum(bool(re.match(r"\s*- ", x)) for x in ls),
            "steps": sum(bool(re.match(r"\s*\d+\. ", x)) for x in ls), "code": p.read_text(encoding="utf-8").count("\n```")}


def anchors(p):
    """Anchors of the headings, as GitHub computes them."""
    return {re.sub(r"[^\w\- ]", "", re.sub(r"^#+ ", "", x).lower()).replace(" ", "-") for x in lines(p) if x.startswith("#")}


def french(p):
    """French version of an English document."""
    return ROOT / "docs" / "fr" / p.relative_to(ROOT / "docs") if ROOT / "docs" in p.parents else p.with_name(p.stem + ".fr.md")


PAIRS = [(p, french(p)) for p in DOCS if p.name not in SINGLE and not p.name.endswith(".fr.md") and ROOT / "docs" / "fr" not in p.parents]


class TwoLanguages(unittest.TestCase):
    def test_every_document_in_both_languages(self):
        for pair in PAIRS:
            for p, other in (pair, pair[::-1]):
                self.assertTrue(p.exists(), f"{p.relative_to(ROOT)} is missing")
                link = Path(os.path.relpath(other, p.parent)).as_posix()
                self.assertIn(f"]({link})", p.read_text(encoding="utf-8"), f"{p.relative_to(ROOT)}: link to the other language")
        # no French document without an English version, nor kept outside docs/fr/
        self.assertEqual(sorted({p for p in DOCS if p.name not in SINGLE} - {p for pair in PAIRS for p in pair}), [])

    def test_same_structure(self):
        for p, fr in PAIRS:
            self.assertEqual(shape(p), shape(fr), p.relative_to(ROOT))

    def test_links(self):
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
