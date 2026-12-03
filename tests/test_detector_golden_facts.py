"""Golden facts for the committed historical snapshot.

These tie the new shared rules (eligibility, IQR) to the saved results, so any
drift is caught before explanations or coverage views build on top of it.

The expected numbers come from the project's verified baseline: 1,074 records,
360 ML-assessed, 44 IQR baseline flags, 18 Isolation Forest flags.

"""
from __future__ import annotations

import unittest
from pathlib import Path

from meteorwatch.data import load_report
from meteorwatch.detectors.features import forest_eligibility
from meteorwatch.detectors.iqr import apply_iqr, fences_from_report

SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "meteorwatch_full_review_report.csv"


def _true_mask(series):
    """Nullable boolean column as a plain bool array: True only where the value is True."""
    return series.fillna(False).astype(bool)


class GoldenFactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SNAPSHOT.exists():
            raise unittest.SkipTest(f"Snapshot not found at {SNAPSHOT}")
        cls.report = load_report(SNAPSHOT.read_bytes())

    def test_headline_counts_are_unchanged(self):
        report = self.report
        self.assertEqual(len(report), 1074)
        self.assertEqual(int(_true_mask(report["ml_assessed"]).sum()), 360)
        self.assertEqual(int(_true_mask(report["baseline_flag"]).sum()), 44)
        self.assertEqual(int(_true_mask(report["iforest_flag"]).sum()), 18)

    def test_computed_eligibility_equals_the_saved_assessed_set(self):
        report = self.report
        eligible = set(report.index[forest_eligibility(report)])
        assessed = set(report.index[_true_mask(report["ml_assessed"])])
        self.assertEqual(
            eligible,
            assessed,
            f"eligible but not saved as assessed: {len(eligible - assessed)}; "
            f"saved as assessed but not eligible: {len(assessed - eligible)}",
        )

    def test_recomputed_iqr_flags_reproduce_the_saved_baseline(self):
        report = self.report
        fences = fences_from_report(report)
        self.assertEqual(fences.reference_size, 1074)
        self.assertAlmostEqual(fences.q1, 0.505149978319906, places=12)
        self.assertAlmostEqual(fences.q3, 1.14921911265538, places=12)
        self.assertAlmostEqual(fences.lower, -0.46095372318330474, places=12)
        self.assertAlmostEqual(fences.upper, 2.1153228141585907, places=12)

        recomputed = apply_iqr(report["energy"], fences)["iqr_flag"]
        saved = report["baseline_flag"]
        comparable = saved.notna() & recomputed.notna()
        self.assertGreater(int(comparable.sum()), 0)

        mismatches = int((_true_mask(recomputed)[comparable] != _true_mask(saved)[comparable]).sum())
        self.assertEqual(
            mismatches,
            0,
            f"{mismatches} of {int(comparable.sum())} comparable records differ "
            f"(fences: lower={fences.lower:.6f}, upper={fences.upper:.6f}, "
            f"q1={fences.q1:.6f}, q3={fences.q3:.6f})",
        )
        self.assertEqual(int(_true_mask(recomputed).sum()), 44)


if __name__ == "__main__":
    unittest.main()
