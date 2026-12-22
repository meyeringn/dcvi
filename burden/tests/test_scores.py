"""Tests for the Climate Burden Index pipeline. Run: python3 -m unittest discover tests"""
import json, statistics, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_scores as B  # noqa: E402

DATA = json.loads((ROOT / "data" / "cbi-philadelphia.json").read_text())
SCORED = [t for t in DATA["tracts"].values() if t["score"] is not None]


class Math(unittest.TestCase):
    def test_weights_match_methodology(self):
        self.assertAlmostEqual(sum(B.WEIGHTS.values()), 1.0)
        self.assertEqual(B.WEIGHTS, {"social": 0.25, "heat": 0.22, "flood": 0.20, "air": 0.18, "housing": 0.15})

    def test_missing_values(self):
        self.assertIsNone(B.val(-999))
        self.assertIsNone(B.val(None))
        self.assertIsNone(B.val("nan"))
        self.assertEqual(B.val("0.5"), 0.5)

    def test_zero_pm25_is_treated_as_missing(self):
        c = B.raw_components({"E_PM": 0, "EPL_PM": 0, "EPL_OZONE": 0.8, "EPL_DSLPM": 0.6}, {})
        self.assertAlmostEqual(c["air"], 0.7)
        c = B.raw_components({"E_PM": 9.1, "EPL_PM": 0.9, "EPL_OZONE": 0.6, "EPL_DSLPM": 0.3}, {})
        self.assertAlmostEqual(c["air"], 0.6)

    def test_rank_ties_at_zero_stay_zero(self):
        q = B.quantiles([0] * 80 + list(range(1, 21)))
        self.assertEqual(B.pct_rank(0, q), 0.0)
        self.assertGreater(B.pct_rank(20, q), 95)

    def test_tiers(self):
        self.assertEqual(B.tier_for(80)[0], "Critical")
        self.assertEqual(B.tier_for(79.9)[0], "High")
        self.assertEqual(B.tier_for(0)[0], "Lower")


class Data(unittest.TestCase):
    def test_every_philadelphia_tract_present(self):
        self.assertEqual(len(DATA["tracts"]), 408)
        self.assertGreater(len(SCORED), 380)

    def test_scores_in_range_and_tiers_consistent(self):
        for t in SCORED:
            self.assertTrue(0 <= t["score"] <= 100)
            self.assertEqual(t["tier"], B.tier_for(t["score"])[0])
            self.assertEqual(set(t["components"]), set(B.LABELS.values()))

    def test_unscored_tracts_explain_why(self):
        for t in DATA["tracts"].values():
            if t["score"] is None:
                self.assertIn(t["reason"], ("No residents counted", "Not enough data"))

    def test_zip_tracts_exist(self):
        for z, info in DATA["zips"].items():
            self.assertRegex(z, r"^\d{5}$")
            for g in info["tracts"]:
                self.assertIn(g, DATA["tracts"])

    def test_disparity_audits(self):
        # methodology.md: tracts with more Disabled residents, more residents of color and
        # more poverty should score higher, reflecting documented disparities.
        for key in ("percent_disabled", "percent_minority", "percent_below_200pct_poverty"):
            pairs = [(t["context"][key], t["score"]) for t in SCORED if t["context"][key] is not None]
            r = statistics.correlation(*zip(*pairs))
            self.assertGreater(r, 0.2, key)

    def test_rebuild_reproduces_committed_scores(self):
        before = json.loads((ROOT / "data" / "cbi-philadelphia.json").read_text())
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_scores.py")], check=True, capture_output=True)
        after = json.loads((ROOT / "data" / "cbi-philadelphia.json").read_text())
        before.pop("built"); after.pop("built")
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
