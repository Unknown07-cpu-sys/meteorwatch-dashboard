# Detector definitions (WP1, part 1)

This page describes what the shared detector code defines today (PR2). PR3 extends it with the frozen Isolation Forest reference and the portable scorer.

**Provenance:** the settings below were recovered by experiment and reproduce the saved flags. They stay labelled **experimentally reproduced** until a primary source confirms the original methodology.

**Scope:** a flag means *selected for human review*. It is not a danger label, and an unflagged record is not certified safe or ordinary. Missing values stay missing; they are never replaced by zero.

## One shared rule for the forest inputs

Code: `meteorwatch/detectors/features.py`

| Item | Definition |
|---|---|
| Feature order | `log10_energy`, `altitude_km`, `speed_km_s` |
| `log10_energy` | `log10(energy)`; missing when energy is missing, zero, negative or non-finite |
| `speed_km_s` | `sqrt(vx² + vy² + vz²)`; missing if any component is missing. A METEORWATCH-derived value, not a NASA/JPL field. The legacy `vel` column is never used |
| Eligible for the forest | energy is finite **and > 0**, altitude is finite, and `vx`, `vy`, `vz` are all finite |

Why energy must be greater than zero: `log10` is undefined at zero or below, so "present" alone is not enough to be scored.

Reason codes for ineligible records: `energy_missing`, `energy_not_positive`, `altitude_missing`, `velocity_missing`.

## IQR baseline

Code: `meteorwatch/detectors/iqr.py`

* Applied to `log10(energy)`; linear-interpolation quartiles; `k = 1.5`.
* Fences are `Q1 - k·IQR` and `Q3 + k·IQR`.
* A record is flagged only when it is **strictly** outside a fence; a value exactly on a fence is not flagged.
* Missing, zero, negative or non-finite energy gives an **unknown** flag (`<NA>`), not False.
* The reference population is every record in the snapshot with positive, finite energy.

## Checks

* `tests/test_detector_features.py` and `tests/test_iqr_baseline.py`: rules and edge cases on small synthetic inputs.
* `tests/test_detector_golden_facts.py`: against the committed snapshot, computed eligibility must equal the saved `ml_assessed` set, and recomputed IQR flags must reproduce the saved baseline flags (44).
