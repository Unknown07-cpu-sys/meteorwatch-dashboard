"""The IQR statistical baseline, as reusable and testable code.

The rule is applied to log10 of reported energy:

* quartiles use linear interpolation (the NumPy default),
* fences are ``Q1 - k * IQR`` and ``Q3 + k * IQR`` with ``k = 1.5``,
* a record is flagged only when it lies *strictly* outside a fence, so a value
  exactly on a fence is not flagged,
* missing, zero, negative or non-finite energy gives an *unknown* flag
  (``<NA>``), never False.

A flag means "selected for human review". It is not a danger label, and an
unflagged record is not certified safe or ordinary.

Provenance: ``k = 1.5``, the percentile method and the reference population were
recovered by experiment. Keep them labelled "experimentally reproduced" until a
primary source confirms the original methodology.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from meteorwatch.detectors.features import ENERGY_COLUMN, log10_energy, to_float_array

IQR_MULTIPLIER = 1.5
MIN_REFERENCE_SIZE = 4


@dataclass(frozen=True)
class IqrFences:
    """Quartiles and fences on the log10-energy scale, plus the reference size."""

    k: float
    q1: float
    q3: float
    lower: float
    upper: float
    reference_size: int

    @property
    def iqr(self) -> float:
        return self.q3 - self.q1


def compute_fences(log10_energy_reference: Any, k: float = IQR_MULTIPLIER) -> IqrFences:
    """Compute fences from a reference sample of log10 energies.

    Non-finite reference values are ignored; ``reference_size`` counts only the
    finite values that were used.
    """
    if not np.isfinite(k) or k <= 0:
        raise ValueError("k must be a positive, finite number.")
    values = to_float_array(log10_energy_reference)
    values = values[np.isfinite(values)]
    if values.size < MIN_REFERENCE_SIZE:
        raise ValueError(
            f"The IQR reference needs at least {MIN_REFERENCE_SIZE} finite log10 energy values; "
            f"got {values.size}."
        )
    q1, q3 = (float(q) for q in np.percentile(values, [25, 75]))
    spread = q3 - q1
    return IqrFences(
        k=float(k),
        q1=q1,
        q3=q3,
        lower=q1 - k * spread,
        upper=q3 + k * spread,
        reference_size=int(values.size),
    )


def fences_from_report(df: pd.DataFrame, k: float = IQR_MULTIPLIER) -> IqrFences:
    """Fences from every record in a loaded report that has usable (positive) energy."""
    return compute_fences(log10_energy(df[ENERGY_COLUMN]), k=k)


def apply_iqr(energy: Any, fences: IqrFences) -> pd.DataFrame:
    """Apply the IQR rule to reported energy.

    Returns one row per input value with:

    * ``log10_energy``: transformed energy (NaN when unusable),
    * ``iqr_flag``: nullable boolean, ``<NA>`` when energy is unusable,
    * ``iqr_distance_beyond_fence``: how far beyond the nearest fence on the
      log10 scale (0.0 when inside; NaN when unknown),
    * ``iqr_side``: ``"upper"``, ``"lower"`` or ``"within"`` (``<NA>`` when unknown).
    """
    index = energy.index if isinstance(energy, pd.Series) else None
    transformed = log10_energy(energy)
    known = np.isfinite(transformed)

    with np.errstate(invalid="ignore"):
        above = known & (transformed > fences.upper)
        below = known & (transformed < fences.lower)

    flag = pd.arrays.BooleanArray(above | below, ~known)
    distance = np.where(
        above,
        transformed - fences.upper,
        np.where(below, fences.lower - transformed, 0.0),
    )
    distance = np.where(known, distance, np.nan)
    side = np.where(above, "upper", np.where(below, "lower", "within")).astype(object)
    side[~known] = None

    return pd.DataFrame(
        {
            "log10_energy": transformed,
            "iqr_flag": pd.Series(flag, index=index),
            "iqr_distance_beyond_fence": distance,
            "iqr_side": pd.Series(side, index=index, dtype="string"),
        },
        index=index,
    )
