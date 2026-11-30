"""DCVI tests. Run: python3 -m unittest discover tests"""
import json, statistics, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_dcvi as D  # noqa: E402

DOC = json.loads((ROOT / "data" / "dcvi-philadelphia.json").read_text())
SCORED = [t for t in DOC["tracts"].values() if t.get("dcvi") is not None]


class Method(unittest.TestCase):
    def test_weights_match_readme(self):
        self.assertEqual(D.DIMENSIONS, {"DPS": 0.40, "CHES": 0.35, "ACS": 0.25})
        self.assertAlmostEqual(sum(D.DPS_WEIGHTS.values()), 1.0)
        self.assertAlmostEqual(sum(D.ACS_WEIGHTS.values()), 1.0)
        self.assertAlmostEqual(sum(D.CHES_WEIGHTS.values()), 1.0)
        self.assertEqual(D.DPS_WEIGHTS["disability_poverty"], 0.35)

    def test_tiers(self):
        self.assertEqual(D.tier_for(80), "Critical")
        self.assertEqual(D.tier_for(79.9), "High")
        self.assertEqual(D.tier_for(19.9), "Minimal")

    def test_haversine(self):
        # City Hall to the Art Museum is about 2 km
        self.assertAlmostEqual(D.haversine_km([-75.1636, 39.9524], [-75.1810, 39.9656]), 2.1, delta=0.3)

    def test_local_rank_larger_distance_is_worse(self):
        r = D.local_rank({"a": 0.5, "b": 2.0, "c": None})
        self.assertLess(r["a"], r["b"])
        self.assertIsNone(r["c"])

    def test_missing_values(self):
        self.assertIsNone(D.num(-999))
        self.assertIsNone(D.weighted({"x": None}, {"x": 1.0}))


class Data(unittest.TestCase):
    def test_all_tracts_present(self):
        self.assertEqual(len(DOC["tracts"]), 408)
        self.assertGreater(len(SCORED), 380)

    def test_scores_consistent(self):
        for t in SCORED:
            self.assertTrue(0 <= t["dcvi"] <= 100)
            self.assertEqual(t["tier"], D.tier_for(t["dcvi"]))
            expected = 0.40 * t["DPS"] + 0.35 * t["CHES"] + 0.25 * t["ACS"]
            self.assertAlmostEqual(t["dcvi"], expected, delta=0.2)

    def test_every_adult_ed_located(self):
        self.assertEqual(DOC["emergency_departments_not_located"], [])
        self.assertGreaterEqual(DOC["adult_emergency_departments"], 18)

    def test_disability_drives_dps(self):
        # Sanity: the DPS should rise with the share of Disabled residents.
        pairs = [(t["values"]["any_disability"], t["DPS"]) for t in SCORED if t["values"]["any_disability"] is not None]
        self.assertGreater(statistics.correlation(*zip(*pairs)), 0.6)

    def test_rebuild_is_reproducible(self):
        before = json.loads((ROOT / "data" / "dcvi-philadelphia.json").read_text())
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_dcvi.py")], check=True, capture_output=True)
        after = json.loads((ROOT / "data" / "dcvi-philadelphia.json").read_text())
        before.pop("built"); after.pop("built")
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
