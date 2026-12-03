"""Shared feature preparation and eligibility for the METEORWATCH detectors.

This module is the single place that defines:

* how speed is derived from the velocity components,
* how reported energy is log10-transformed, and
* which records are eligible for the Isolation Forest.

Rules that must never be broken here:

* Missing stays missing. Nothing is ever replaced by zero.
* Non-finite values (NaN, +/-inf) count as missing.
* ``speed_km_s`` is a METEORWATCH-derived Euclidean magnitude of ``vx``, ``vy``
  and ``vz``. It is not a NASA/JPL field, and the legacy ``vel`` column is never
  used as a substitute.

Eligibility rule (one definition, used everywhere): a record is eligible for the
forest only when reported energy is finite **and greater than zero** (so that
``log10`` is defined), altitude is finite, and all three velocity components are
finite.

Column names follow ``meteorwatch.data.load_report``: ``energy`` (1e10 J),
``alt`` (km), ``vx``, ``vy``, ``vz`` (km/s).
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

ENERGY_COLUMN = "energy"
ALTITUDE_COLUMN = "alt"
VELOCITY_COLUMNS = ("vx", "vy", "vz")
FOREST_INPUT_COLUMNS = (ENERGY_COLUMN, ALTITUDE_COLUMN, *VELOCITY_COLUMNS)

# Feature order is part of the detector definition. Do not reorder.
FOREST_FEATURES = ("log10_energy", "altitude_km", "speed_km_s")

REASON_ENERGY_MISSING = "energy_missing"
REASON_ENERGY_NOT_POSITIVE = "energy_not_positive"
REASON_ALTITUDE_MISSING = "altitude_missing"
REASON_VELOCITY_MISSING = "velocity_missing"


def to_float_array(values: Any) -> np.ndarray:
    """Return ``values`` as a float64 array in which anything unusable is NaN.

    Text that cannot be read as a number becomes NaN (missing). It is never
    turned into a number.
    """
    series = pd.Series(values)
    numbers = pd.to_numeric(series, errors="coerce")
    return numbers.to_numpy(dtype="float64", na_value=np.nan)


def speed_km_s(vx: Any, vy: Any, vz: Any) -> np.ndarray:
    """Euclidean speed ``sqrt(vx^2 + vy^2 + vz^2)``; NaN if any component is missing."""
    x, y, z = (to_float_array(component) for component in (vx, vy, vz))
    valid = np.isfinite(x) & np.isfinite(y) & np.isfinite(z)
    speed = np.full(x.shape, np.nan)
    speed[valid] = np.sqrt(x[valid] ** 2 + y[valid] ** 2 + z[valid] ** 2)
    return speed


def log10_energy(energy: Any) -> np.ndarray:
    """``log10`` of reported energy; NaN when energy is missing, zero or negative."""
    values = to_float_array(energy)
    with np.errstate(invalid="ignore"):
        usable = np.isfinite(values) & (values > 0)
    transformed = np.full(values.shape, np.nan)
    transformed[usable] = np.log10(values[usable])
    return transformed


def _column(df: pd.DataFrame, name: str) -> np.ndarray:
    """A column as float64, or an all-missing array when the column is absent."""
    if name in df.columns:
        return to_float_array(df[name])
    return np.full(len(df), np.nan)


def _inputs(df: pd.DataFrame) -> dict[str, np.ndarray]:
    return {name: _column(df, name) for name in FOREST_INPUT_COLUMNS}


def _eligibility_mask(inputs: dict[str, np.ndarray]) -> np.ndarray:
    energy = inputs[ENERGY_COLUMN]
    with np.errstate(invalid="ignore"):
        energy_ok = np.isfinite(energy) & (energy > 0)
    altitude_ok = np.isfinite(inputs[ALTITUDE_COLUMN])
    velocity_ok = np.ones(len(energy), dtype=bool)
    for name in VELOCITY_COLUMNS:
        velocity_ok &= np.isfinite(inputs[name])
    return energy_ok & altitude_ok & velocity_ok


def forest_eligibility(df: pd.DataFrame) -> pd.Series:
    """Boolean Series: True where the record can be scored by the Isolation Forest.

    A missing input column means nobody in that file is eligible; it never
    raises and never guesses.
    """
    mask = _eligibility_mask(_inputs(df))
    return pd.Series(mask, index=df.index, name="forest_eligible", dtype=bool)


def forest_ineligibility_reasons(df: pd.DataFrame) -> pd.Series:
    """Why each record is not eligible, as ``;``-joined codes ("" when eligible).

    Codes: ``energy_missing``, ``energy_not_positive``, ``altitude_missing``,
    ``velocity_missing`` (any of vx, vy, vz). Useful for coverage reconciliation
    and for explanations that must name the missing inputs.
    """
    inputs = _inputs(df)
    energy = inputs[ENERGY_COLUMN]
    energy_finite = np.isfinite(energy)
    with np.errstate(invalid="ignore"):
        not_positive = energy_finite & ~(energy > 0)
    velocity_missing = np.zeros(len(energy), dtype=bool)
    for name in VELOCITY_COLUMNS:
        velocity_missing |= ~np.isfinite(inputs[name])

    checks = (
        (REASON_ENERGY_MISSING, ~energy_finite),
        (REASON_ENERGY_NOT_POSITIVE, not_positive),
        (REASON_ALTITUDE_MISSING, ~np.isfinite(inputs[ALTITUDE_COLUMN])),
        (REASON_VELOCITY_MISSING, velocity_missing),
    )
    joined = [
        ";".join(code for code, mask in checks if mask[position])
        for position in range(len(energy))
    ]
    return pd.Series(joined, index=df.index, name="forest_ineligibility_reasons", dtype=object)


def prepare_forest_features(df: pd.DataFrame) -> pd.DataFrame:
    """The three forest features for every row, plus ``forest_eligible``.

    Feature values are present only for eligible rows; every other row holds NaN
    (missing), never zero. Values are float64, in ``FOREST_FEATURES`` order.
    Speed is always recomputed from ``vx``, ``vy``, ``vz``; any existing ``vel``
    or ``component_speed`` column is ignored. The input frame is not modified.
    """
    inputs = _inputs(df)
    eligible = _eligibility_mask(inputs)
    features = pd.DataFrame(
        {
            "log10_energy": np.where(eligible, log10_energy(inputs[ENERGY_COLUMN]), np.nan),
            "altitude_km": np.where(eligible, inputs[ALTITUDE_COLUMN], np.nan),
            "speed_km_s": np.where(
                eligible,
                speed_km_s(inputs["vx"], inputs["vy"], inputs["vz"]),
                np.nan,
            ),
        },
        index=df.index,
    )
    features["forest_eligible"] = eligible
    return features[[*FOREST_FEATURES, "forest_eligible"]]


def forest_feature_matrix(df: pd.DataFrame) -> np.ndarray:
    """float64 matrix, shape (n_eligible, 3), columns in ``FOREST_FEATURES`` order."""
    prepared = prepare_forest_features(df)
    eligible_rows = prepared.loc[prepared["forest_eligible"], list(FOREST_FEATURES)]
    return eligible_rows.to_numpy(dtype="float64")
