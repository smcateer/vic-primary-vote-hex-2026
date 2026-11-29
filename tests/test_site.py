import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_site import statewide_order

def fixture():
    return [
        {"district": str(i), "formal_votes": "100" if i else "10000",
         "coalition_votes": "60" if i else "0", "labor_votes": "0" if i else "10000",
         "greens_votes": "10" if i else "0", "one_nation_votes": "20" if i else "0",
         "other_votes": "10" if i else "0"}
        for i in range(88)
    ]

class TestStatewideOrder(unittest.TestCase):
    def test_weighted_order(self):
        order = statewide_order(fixture())
        self.assertEqual(order[0][0], "labor")
        self.assertAlmostEqual(sum(pct for _, pct in order), 100)
        self.assertAlmostEqual(order[0][1], 100 * 10000 / 18700)

    def test_bad_counts(self):
        rows = fixture()
        rows[0]["formal_votes"] = "5"
        with self.assertRaises(ValueError):
            statewide_order(rows)

    def test_missing_district(self):
        with self.assertRaises(ValueError):
            statewide_order(fixture()[:-1])
