"""Unit tests of the map background (scripts/worldmap.py and the file it writes, src/static/assets/world.js)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import worldmap  # noqa: E402


class Join(unittest.TestCase):
    def test_shared_border_disappears(self):
        left = [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]
        right = [[1, 0], [2, 0], [2, 1], [1, 1], [1, 0]]
        ring, = worldmap.join([left, right])
        self.assertEqual(ring[0], ring[-1])
        self.assertEqual(sorted(ring[1:]), [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)])

    def test_separate_outlines_stay(self):
        island = [[5, 5], [6, 5], [6, 6], [5, 5]]
        self.assertEqual(len(worldmap.join([[[0, 0], [1, 0], [1, 1], [0, 0]], island])), 2)


class Background(unittest.TestCase):
    def setUp(self):
        self.world = json.loads(re.search(r"= (\{.*\});", worldmap.OUT.read_text(encoding="utf-8"))[1])

    def test_no_large_area_without_a_country(self):
        # regression: Somaliland and Northern Cyprus in grey, without a name. Only the Siachen glacier remains
        self.assertEqual(self.world["land"].count("M"), 1)

    def test_joined_countries_have_no_inner_border(self):
        for code in worldmap.PART_OF.values():
            self.assertEqual(self.world["p"][code].count("M"), 1, code)


if __name__ == "__main__":
    unittest.main()
