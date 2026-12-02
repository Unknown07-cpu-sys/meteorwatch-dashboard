"""Tests for the shared detector features and the single eligibility rule."""
from __future__ import annotations

import unittest
import warnings

import numpy as np
import pandas as pd

from meteorwatch.data import load_report
from meteorwatch.detectors.features import (
    FOREST_FEATURES,
    forest_eligibility,
    forest_feature_matrix,
    forest_ineligibility_reasons,
    log10_energy,
    prepare_forest_features,
    speed_km_s,
)


def _frame(**overrides) -> pd.DataFrame:
    """One fully populated, eligible record, with optional column overrides."""
    row = {"energy": 100.0, "alt": 40.0, "vx": 3.0, "vy": 4.0, "vz": 12.0}
    row.update(overrides)
    return pd.DataFrame([row])


class SpeedTests(unittest.TestCase):
    def test_speed_is_euclidean_magnitude(self):
        np.testing.assert_allclose(speed_km_s([3.0], [4.0], [12.0]), [13.0], rtol=0)

    def test_negative_components_are_fine(self):
        np.testing.assert_allclose(speed_km_s([-3.0], [-4.0], [-12.0]), [13.0], rtol=0)

    def test_any_missing_component_leaves_speed_missing(self):
        for missing in range(3):
            components = [[3.0], [4.0], [12.0]]
            components[missing] = [np.nan]
            with self.subTest(missing=missing):
                self.assertTrue(np.isnan(speed_km_s(*components)[0]))

    def test_infinite_component_counts_as_missing(self):
        self.assertTrue(np.isnan(speed_km_s([np.inf], [4.0], [12.0])[0]))

    def test_unreadable_text_is_missing_not_zero(self):
        self.assertTrue(np.isnan(speed_km_s(["fast"], [4.0], [12.0])[0]))


class LogEnergyTests(unittest.TestCase):
    def test_positive_energy_is_log10(self):
        np.testing.assert_allclose(log10_energy([1.0, 10.0, 100.0]), [0.0, 1.0, 2.0])

    def test_missing_zero_negative_and_infinite_energy_are_missing(self):
        result = log10_energy([np.nan, 0.0, -5.0, np.inf, -np.inf])
        self.assertTrue(np.isnan(result).all())

    def test_no_numpy_warnings_for_unusable_energy(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            log10_energy([np.nan, 0.0, -5.0, np.inf])


class EligibilityTests(unittest.TestCase):
    def test_complete_record_is_eligible(self):
        self.assertTrue(bool(forest_eligibility(_frame()).iloc[0]))

    def test_each_missing_input_makes_a_record_ineligible(self):
        for column in ("energy", "alt", "vx", "vy", "vz"):
            with self.subTest(column=column):
                self.assertFalse(bool(forest_eligibility(_frame(**{column: np.nan})).iloc[0]))

    def test_zero_or_negative_energy_is_not_eligible(self):
        # Closes the gap where "present" energy of 0 or below would pass eligibility
        # and then fail log10.
        for energy in (0.0, -1.0):
            with self.subTest(energy=energy):
                frame = _frame(energy=energy)
                self.assertFalse(bool(forest_eligibility(frame).iloc[0]))
                self.assertIn("energy_not_positive", forest_ineligibility_reasons(frame).iloc[0])

    def test_infinite_inputs_are_not_eligible(self):
        for column in ("energy", "alt", "vx"):
            with self.subTest(column=column):
                self.assertFalse(bool(forest_eligibility(_frame(**{column: np.inf})).iloc[0]))

    def test_zero_altitude_and_zero_velocity_are_real_values(self):
        frame = _frame(alt=0.0, vx=0.0, vy=0.0, vz=0.0)
        self.assertTrue(bool(forest_eligibility(frame).iloc[0]))

    def test_absent_columns_mean_not_eligible_and_never_raise(self):
        frame = pd.DataFrame({"energy": [100.0, 200.0]})
        self.assertFalse(forest_eligibility(frame).any())
        self.assertEqual(len(forest_feature_matrix(frame)), 0)

    def test_index_is_preserved(self):
        frame = _frame()
        frame.index = [41]
        self.assertEqual(list(forest_eligibility(frame).index), [41])


class IneligibilityReasonTests(unittest.TestCase):
    def test_eligible_rows_have_no_reason(self):
        self.assertEqual(forest_ineligibility_reasons(_frame()).iloc[0], "")

    def test_reasons_name_every_problem(self):
        frame = _frame(energy=np.nan, alt=np.nan, vz=np.nan)
        self.assertEqual(
            forest_ineligibility_reasons(frame).iloc[0],
            "energy_missing;altitude_missing;velocity_missing",
        )

    def test_reasons_agree_with_eligibility_for_every_pattern(self):
        patterns = []
        for energy in (100.0, 0.0, np.nan):
            for alt in (40.0, np.nan):
                for vx in (3.0, np.nan):
                    patterns.append({"energy": energy, "alt": alt, "vx": vx, "vy": 4.0, "vz": 12.0})
        frame = pd.DataFrame(patterns)
        eligible = forest_eligibility(frame)
        reasons = forest_ineligibility_reasons(frame)
        self.assertEqual(list(eligible), [reason == "" for reason in reasons])


class PrepareFeaturesTests(unittest.TestCase):
    def test_columns_and_order(self):
        prepared = prepare_forest_features(_frame())
        self.assertEqual(list(prepared.columns), [*FOREST_FEATURES, "forest_eligible"])

    def test_values_for_an_eligible_record(self):
        prepared = prepare_forest_features(_frame(energy=100.0, alt=40.0))
        self.assertAlmostEqual(prepared.loc[0, "log10_energy"], 2.0)
        self.assertAlmostEqual(prepared.loc[0, "altitude_km"], 40.0)
        self.assertAlmostEqual(prepared.loc[0, "speed_km_s"], 13.0)

    def test_ineligible_rows_hold_missing_never_zero(self):
        frame = pd.concat([_frame(), _frame(vy=np.nan)], ignore_index=True)
        prepared = prepare_forest_features(frame)
        self.assertTrue(prepared.loc[1, list(FOREST_FEATURES)].isna().all())
        self.assertFalse(bool(prepared.loc[1, "forest_eligible"]))

    def test_speed_comes_from_components_not_legacy_columns(self):
        frame = _frame()
        frame["vel"] = 99.0
        frame["component_speed"] = 77.0
        self.assertAlmostEqual(prepare_forest_features(frame).loc[0, "speed_km_s"], 13.0)

    def test_input_frame_is_not_modified(self):
        frame = _frame()
        before = frame.copy(deep=True)
        prepare_forest_features(frame)
        forest_eligibility(frame)
        forest_ineligibility_reasons(frame)
        pd.testing.assert_frame_equal(frame, before)

    def test_feature_matrix_has_only_eligible_rows_in_feature_order(self):
        frame = pd.concat([_frame(), _frame(energy=np.nan), _frame(energy=1000.0, alt=55.0)], ignore_index=True)
        matrix = forest_feature_matrix(frame)
        self.assertEqual(matrix.shape, (2, 3))
        self.assertEqual(matrix.dtype, np.float64)
        np.testing.assert_allclose(matrix[0], [2.0, 40.0, 13.0])
        np.testing.assert_allclose(matrix[1], [3.0, 55.0, 13.0])


class LoaderConsistencyTests(unittest.TestCase):
    """The loader and the detectors must agree on speed until the loader reuses this module."""

    HEADER = "date,energy,review_status,vx,vy,vz,alt"

    def test_loader_component_speed_matches_shared_speed(self):
        payload = (
            f"{self.HEADER}\n"
            "2020-01-01,5,Not flagged by either method,3,4,12,40\n"
            "2020-01-02,5,Not flagged by either method,-1.5,2.25,0.5,35\n"
            "2020-01-03,5,Not flagged by either method,3,,12,40\n"
        ).encode()
        frame = load_report(payload)
        shared = speed_km_s(frame["vx"], frame["vy"], frame["vz"])
        np.testing.assert_allclose(
            frame["component_speed"].to_numpy(dtype=float, na_value=np.nan),
            shared,
            rtol=1e-12,
            equal_nan=True,
        )


if __name__ == "__main__":
    unittest.main()
