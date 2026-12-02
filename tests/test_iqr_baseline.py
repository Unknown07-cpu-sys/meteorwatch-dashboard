"""Tests for the IQR baseline detector."""
from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from meteorwatch.detectors.iqr import IqrFences, apply_iqr, compute_fences, fences_from_report


def _fences(lower: float = 0.0, upper: float = 2.0) -> IqrFences:
    return IqrFences(k=1.5, q1=0.5, q3=1.5, lower=lower, upper=upper, reference_size=100)


class FenceTests(unittest.TestCase):
    def test_fences_on_a_known_sample(self):
        fences = compute_fences([1, 2, 3, 4, 5, 6, 7, 8])
        self.assertAlmostEqual(fences.q1, 2.75)
        self.assertAlmostEqual(fences.q3, 6.25)
        self.assertAlmostEqual(fences.iqr, 3.5)
        self.assertAlmostEqual(fences.lower, -2.5)
        self.assertAlmostEqual(fences.upper, 11.5)
        self.assertEqual(fences.reference_size, 8)
        self.assertEqual(fences.k, 1.5)

    def test_non_finite_reference_values_are_ignored_and_not_counted(self):
        fences = compute_fences([1, 2, 3, 4, 5, 6, 7, 8, np.nan, np.inf])
        self.assertEqual(fences.reference_size, 8)
        self.assertAlmostEqual(fences.q1, 2.75)

    def test_too_small_a_reference_is_rejected(self):
        with self.assertRaises(ValueError):
            compute_fences([1.0, 2.0, 3.0])
        with self.assertRaises(ValueError):
            compute_fences([np.nan] * 10)

    def test_invalid_multiplier_is_rejected(self):
        for k in (0, -1.5, np.nan, np.inf):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    compute_fences([1, 2, 3, 4, 5], k=k)

    def test_fences_are_immutable(self):
        with self.assertRaises(Exception):
            _fences().upper = 5.0  # type: ignore[misc]

    def test_fences_from_report_use_only_positive_finite_energy(self):
        report = pd.DataFrame({"energy": [1.0, 10.0, 100.0, 1000.0, 0.0, -3.0, np.nan]})
        fences = fences_from_report(report)
        self.assertEqual(fences.reference_size, 4)
        self.assertAlmostEqual(fences.q1, 0.75)
        self.assertAlmostEqual(fences.q3, 2.25)


class ApplyTests(unittest.TestCase):
    def test_flags_follow_the_fences_and_report_side_and_distance(self):
        result = apply_iqr([100.0, 1000.0, 0.5, 10.0], _fences(lower=0.0, upper=2.0))
        # log10: 2.0 (on the upper fence), 3.0 (above), about -0.301 (below), 1.0 (inside)
        self.assertEqual(list(result["iqr_flag"]), [False, True, True, False])
        self.assertEqual(list(result["iqr_side"]), ["within", "upper", "lower", "within"])
        self.assertAlmostEqual(result.loc[1, "iqr_distance_beyond_fence"], 1.0)
        self.assertAlmostEqual(result.loc[2, "iqr_distance_beyond_fence"], 0.30102999566, places=9)
        self.assertEqual(result.loc[0, "iqr_distance_beyond_fence"], 0.0)
        self.assertEqual(result.loc[3, "iqr_distance_beyond_fence"], 0.0)

    def test_a_value_exactly_on_a_fence_is_not_flagged(self):
        result = apply_iqr([100.0, 1.0], _fences(lower=0.0, upper=2.0))
        self.assertEqual(list(result["iqr_flag"]), [False, False])

    def test_unusable_energy_is_unknown_not_false(self):
        result = apply_iqr([np.nan, 0.0, -2.0, np.inf, 100.0], _fences())
        self.assertEqual(result["iqr_flag"].isna().tolist(), [True, True, True, True, False])
        self.assertTrue(result.loc[:3, "iqr_distance_beyond_fence"].isna().all())
        self.assertTrue(result["iqr_side"].isna().tolist()[:4] == [True, True, True, True])
        self.assertTrue(result["log10_energy"].iloc[:4].isna().all())

    def test_flag_column_uses_nullable_boolean_like_the_loader(self):
        result = apply_iqr([100.0, np.nan], _fences())
        self.assertEqual(str(result["iqr_flag"].dtype), "boolean")

    def test_series_index_is_preserved(self):
        energy = pd.Series([100.0, 1000.0], index=[7, 9])
        result = apply_iqr(energy, _fences())
        self.assertEqual(list(result.index), [7, 9])
        self.assertEqual(bool(result.loc[9, "iqr_flag"]), True)

    def test_result_does_not_depend_on_batch_size(self):
        energies = np.concatenate([np.logspace(-1, 4, 50), [np.nan, 0.0]])
        fences = compute_fences(np.log10(np.logspace(0, 3, 200)))
        whole = apply_iqr(energies, fences)
        parts = pd.concat([apply_iqr(energies[:13], fences), apply_iqr(energies[13:], fences)], ignore_index=True)
        pd.testing.assert_frame_equal(whole.reset_index(drop=True), parts, check_dtype=False)


if __name__ == "__main__":
    unittest.main()
