# METEORWATCH Phase 2: Implementation Plan (WP1 to WP3)

Status: implementation proposal; documentation only. Decisions D1-D5 below are the decisions recorded in this document. Nine additional pending design decisions were referenced during review, but their authoritative list is unavailable in the source materials for this revision. They are not reconstructed or treated as approved. Record and approve them before implementing any affected scope. No application or detector code is changed by the pull request that adds this file.
Prepared: 2026-11-08 (GMT). Revised after review: 2026-11-16 (GMT). Baseline commit and CI status: see [PHASE2_BASELINE.md](PHASE2_BASELINE.md).

This plan covers three work packages. A fourth (a data refresh) is outlined in section 9 and is **not scheduled**; whether to proceed is decided at the review point after PR6.

## 1. Approved decisions

| ID | Decision | Applied in |
|---|---|---|
| D1 | Bring both detectors into the repository, with reproducibility tests. | Sections 4 and 5 |
| D2 | Data refresh happens offline through a reviewed pull request, never from the live dashboard. | Section 9 |
| D3 | Freeze the detector reference. Document how the fitted model, preprocessing and cutoff are preserved, not just parameters and seed. | Section 4 |
| D4 | WP1 to WP3 first, then review, then decide on the refresh. | Section 8 |
| D5 | Label the recovered settings **experimentally reproduced** until the original methodology is confirmed. | Section 3 |

Final technical requirements, and where each is specified:

| ID | Requirement | Section |
|---|---|---|
| R1 | Stronger portable-forest parity tests (cutoff boundary, repeated values, out-of-range values, several batch sizes, explicit parity with `decision_function()`). | 5 |
| R2 | Record every Isolation Forest parameter, including `max_features`, `bootstrap`, `max_samples`, feature order, dtype and `random_state`. | 4 |
| R3 | Document the Euclidean speed calculation from `vx`, `vy`, `vz`. | 4 |
| R4 | Evidence carries units, record identity and detector-reference version, and tests prove the values match the record or reference. | 6 |
| R5 | Define percentage denominators, keep computed eligibility distinct from the saved `ml_assessed`, and use GMT throughout. | 7 |
| R6 | Keep the runtime Python requirement separate from development dependencies. | 8 |
| R7 | Preserve the NASA/JPL Fair Use requirements for the future refresh. | 9 |

**Protected files.** Phase 2 pull requests do not edit `app.py`, `requirements.txt`, `requirements-dev.txt`, `CHANGELOG.md`, `README.md` or `.gitignore` without separate approval. Where this plan needs a change to one of them, it says so and the change is proposed, not made. (PR3 proposes one line in `requirements-dev.txt`; this is not pre-approved and requires separate explicit approval before any edit; see section 8.)

## 2. Scientific and data rules (unchanged)

1. METEORWATCH analyses historical records. It does not predict impacts.
2. A flag means a record was selected for review, not that it is dangerous.
3. An unflagged record is not certified safe.
4. Missing measurements stay missing. They are never zero.
5. Coordinates are the location of peak brightness, not a ground impact site.
6. Agreement between detectors measures agreement, not accuracy.
7. The catalogue is not a complete census.
8. Saved detector flags, scores and statuses are never changed silently.

## 3. Provenance and labelling (D5)

**Rule.** Wherever the Isolation Forest or IQR settings are described, use **experimentally reproduced**. Do not write verified, original or confirmed until a primary source is found.

| Group | Contents | Basis |
|---|---|---|
| Documented in the repository | IQR rule on log-transformed energy. Isolation Forest on log-energy, altitude and speed from the velocity components, only where all inputs are present. 5% contamination. A "v2/v3 model experiment" is mentioned in a data-quality check. | README and app text |
| Recovered by experiment | IQR multiplier 1.5; log base 10 (base e gives identical flags); 300 trees; seed 42; flag rule *decision score below 0*; fit on all 360 complete records. | Reproduces 1,074 of 1,074 baseline flags and 360 of 360 forest flags; saved scores match a refit to within 2e-16. |
| Unknown | Who ran it, where, when, on which data snapshot, with which software versions; what "v2/v3" were; whether other settings were tried first. | Not in the repository |

Fixed wording for any document, panel or prompt:

> The Isolation Forest settings were recovered by experiment. They reproduce every saved flag exactly, and the saved scores to within 2e-16 (the largest difference observed, which is floating-point rounding). The original methodology has not been confirmed.

Investigation checklist (no code changes needed):
1. `git log --all --oneline -S"IsolationForest"` and `git log --all --oneline -S"contamination"`.
2. `git log --all --diff-filter=D --name-only --format= -- '*.ipynb' '*.py' | sort -u`.
3. `git log --diff-filter=A --format='%h %ad %s' -- '*.csv'`.
4. Look for a Colab or Drive notebook; check old issues, pull-request text and team chat.
5. Ask every teammate who generated the CSV, and what "v2/v3" meant.

The label becomes "confirmed" only when a primary source (notebook, commit or the author's written statement) matches the recovered settings.

## 4. Preserving the detectors (D3, R2, R3)

### 4.1 Options tested (scikit-learn 1.8.0, this catalogue)

| Option | Result | Verdict |
|---|---|---|
| Refit from the recipe | Every refit was bitwise identical to the first (same library version, including with `n_jobs=2`). Differs from the saved scores by at most 1.96e-16, so it is **not** bit-for-bit equal to them. | Audit only. It depends on the library version. |
| Pickle the fitted model | 3.0 MB; tied to one scikit-learn version; executes code when loaded. | Rejected. |
| Export the fitted trees; score with numpy only | 214 KB compressed (300 trees, 168,350 node entries). | **Adopted**, with the float32 rule below. |

### 4.2 The float32 rule (found while preparing this plan)

scikit-learn casts inputs to **float32** before comparing them with split thresholds (thresholds are float64). A numpy scorer that compares the float64 inputs as given matched on random points, but disagreed with scikit-learn near thresholds and at the cutoff.

Largest differences measured between the numpy scorer and `decision_function()` during Phase 2 preparation (17,184 test points):

| Input set | Without float32 cast | With float32 cast |
|---|---|---|
| Training records; random points inside and outside the range; extreme values; repeated records | 0 | 0 |
| 2,520 values at or next to split thresholds | 2.2e-3 | 5.55e-17 |
| 4 points on either side of the cutoff discontinuity | 2 of 4 flags wrong | 0 flags wrong |

With the cast, **0 of 17,184 flags were wrong**, and the largest score difference was 5.55e-17 (a quarter of the double-precision machine epsilon, 2.2e-16, and only on the threshold cases). Saved scores differ from the numpy scorer and from a refit by at most 1.96e-16. **Scores are therefore close to equal but are not claimed to be bit-for-bit equal.** The same figures were measured on scikit-learn 1.8.0 and again on 1.9.1 with numpy 2.5.4, including a refit that reproduces every saved flag.

**The portable scorer must cast its input to float32 in the same way scikit-learn does.** This is recorded as `input_dtype` in the reference. These figures are measurements, not guarantees. The acceptance criteria, which allow for floating-point rounding, are in section 5 under "Numerical criteria".

### 4.3 The reference bundle

```
data/detectors/v1/
  reference.json        human-readable: version, status label, preprocessing, fences, parameters, cutoff, fingerprints
  iforest_model.npz     the fitted forest as plain arrays
  training_set.csv      the 360 training rows: GMT timestamp and the three engineered features
```

Three layers of preservation:

| Layer | Preserved | Used for |
|---|---|---|
| 1. Artifact (authoritative) | Forest arrays and `reference.json`, read with `numpy.load(..., allow_pickle=False)`. | Scoring any record, now and in a future refresh. Never refit during a refresh. |
| 2. Recipe (audit) | All parameters (4.4), library versions and `training_set.csv`. | A development-only check that the artifact can be regenerated. Flags must agree exactly and scores must agree within the section 5 tolerance. A mismatch warns; it never overwrites the artifact. |
| 3. Fingerprints | SHA-256 over array contents, dtypes and shapes (not file bytes), the training matrix, and the list of flagged record keys. Scores are **not** hashed: they are stored and compared with the tolerance in section 5. | CI recomputes them. |

**Fingerprint distinction.** The hashes in this table are detector-reference/artifact fingerprints and do not include floating-point score columns. The separate saved-detector-results fingerprint in `PHASE2_BASELINE.md` is a canonical hash of the historical CSV result rows and deliberately includes each saved `iforest_score` using `repr(float(score))`. These serve different purposes: artifact integrity versus saved-snapshot parity.

**Version rules.** `v1` is immutable. A different fit, fences or features create `v2` in a new folder, with a report of which records change flags, a CHANGELOG entry and explicit approval. Two pinned constants live inside the tests, so editing the bundle and `reference.json` together still fails visibly: the v1 fingerprints, and a fingerprint of the saved detector results in the shipped CSV (method in PHASE2_BASELINE.md).

### 4.4 Every parameter, recorded explicitly (R2)

`reference.json` stores the library's own `get_params()` output verbatim, plus the resolved values, and the feature definition. Values measured for v1:

| Item | Value |
|---|---|
| `n_estimators` | 300 |
| `max_samples` | `"auto"`, resolved `max_samples_` = 256 |
| `max_features` | 1.0 (every tree uses all three features, in order 0, 1, 2) |
| `bootstrap` | false |
| `contamination` | 0.05 |
| `random_state` | 42 |
| `n_jobs`, `warm_start`, `verbose` | null, false, 0 |
| `offset_` (library) | -0.559014109444637 |
| Flag rule | `decision_function(x) < 0` (strict: exactly 0 is not flagged) |
| `n_features_in_` | 3 |
| Feature order | `log10_energy`, `altitude_km`, `speed_km_s` |
| Training matrix dtype | float64 |
| Input dtype inside the trees | float32 |
| Artifact arrays | children: int32; feature: int16; thresholds and path adjustments: float64 |
| Built with | scikit-learn 1.8.0, plus numpy and Python versions recorded at build time |
| Training set | 360 records: all with energy, altitude, vx, vy and vz present |

Contamination is a training-time setting, not a promised flag rate. New records are judged against the frozen cutoff and may be flagged more or less often than 5%.

**IQR reference.** log10 energy; k = 1.5; numpy percentile method `linear`; Q1 0.505149978319906, Q3 1.14921911265538; lower fence -0.46095372318330474 and upper fence 2.1153228141585907 (energy approximately 0.35 to 130.4 in units of 10^10 J); reference size 1,074. Records with missing, zero, negative or non-finite energy get an unknown flag, never False.

### 4.5 Speed from the velocity components (R3)

```
speed_km_s = sqrt(vx^2 + vy^2 + vz^2)      (Euclidean norm, float64, km/s)
```

- Computed by METEORWATCH. It is **not** a NASA/JPL field.
- Computed only when `vx`, `vy` and `vz` are all present. If any is missing, the speed is missing (not zero, and not computed from the others).
- A rotation of the coordinate frame does not change the norm, so the formula does not depend on the frame. What the speed is *relative to* is defined by the NASA/JPL field definitions, which this project cites and does not restate or reinterpret.
- The legacy `vel` column is **not used** by the detectors. It is also **not the same quantity**: for the 363 records that have both, `vel` and the Euclidean speed differ by a median of 0.025 km/s and up to 18.4 km/s, and only 64 agree within 0.01 km/s.
- Tests: (3, 4, 12) gives 13; one missing component gives missing; negative components are allowed; the same value is produced in the loader, the features module and the agent.

## 5. WP1: Reproducible detectors (size S to M)

**New files**

| File | Content |
|---|---|
| `meteorwatch/detectors/features.py` | PR2 implementation: `prepare_forest_features(frame)` returns the three features plus `forest_eligible`; `forest_eligibility(frame)`, `forest_ineligibility_reasons(frame)`, `forest_feature_matrix(frame)`, `speed_km_s(...)` and `log10_energy(...)` expose the shared rules. |
| `meteorwatch/detectors/iqr.py` | PR2 implementation: `compute_fences(log10_energy_reference, k=1.5)`, `fences_from_report(report, k=1.5)` and `apply_iqr(energy, fences)`. The result includes log10 energy, nullable flag, distance beyond the fence and side. Unusable energy gives an unknown flag. |
| `meteorwatch/detectors/forest.py` | `PortableForest.load(path)`, `.decision_function(X)`, `.flags(X)`, numpy only. `fit_forest(...)` and `export_portable(...)` import scikit-learn lazily and are development-only. |
| `meteorwatch/detectors/reference.py` | Load, validate and fingerprint-check a `DetectorReference`. |
| `scripts/build_detector_reference.py` | `--build` writes a version folder. `--verify` (used by CI) checks fingerprints and refits, and writes nothing. |
| `data/detectors/v1/`, `docs/DETECTORS.md`, `tests/test_detectors*.py` | Bundle, documentation, tests. |

`PortableForest` rejects non-finite input and wrong feature counts with `ValueError`, as scikit-learn does.

### Numerical criteria (R1)

Flags are decisions, so they must agree exactly. Scores are floating-point numbers computed in a different order by two implementations, so they are compared with a stated tolerance. Both constants are defined once, in the test module, and changing either requires a change to this plan.

| Comparison | Criterion |
|---|---|
| Flags: portable scorer against scikit-learn (`predict() == -1`), and against the saved flags | **Identical** for every test point. No tolerance. |
| Scores: portable scorer against scikit-learn `decision_function()` | Absolute difference at most `SCORE_ATOL` = 1e-12, with relative tolerance 0 |
| Scores: portable scorer, or a refit, against the saved `iforest_score` | Absolute difference at most `SCORE_ATOL`, with relative tolerance 0 |
| Same implementation, same machine and library versions: repeated rows, batch sizes, input types, repeated runs | Bitwise identical (measured for refits and batch sizes; required of the portable scorer) |
| Fingerprints (model arrays, training matrix, flagged-key list) | Exact hash equality, on the pinned library version |
| Flag margin guard | Every test point used in a flag assertion has an absolute decision score above `MARGIN_MIN` = 1e-9, so floating-point rounding cannot decide a flag. A point that violates this is reported by name and the test fails for review. The tolerance is never widened silently. |

Why an absolute tolerance of 1e-12 and a relative tolerance of 0: decision scores lie in a small range around zero (the real records' scores run from about -0.23 to 0.19), so an absolute bound is easier to interpret than a relative one, and a relative bound would become meaningless near the cutoff, where the score is close to 0. The largest differences measured are 5.55e-17 (portable scorer against scikit-learn, 17,184 test points) and 1.96e-16 (against the saved scores). 1e-12 is about 18,000 times the first and about 5,000 times the second, so it is not a tight fit to one machine. It is about 90 million times smaller than the smallest margin from zero among all test points (9.2e-5), so it cannot change a flag. Measured wrong flags: 0.

### Parity test matrix (R1)

The reference for every row is `sklearn.ensemble.IsolationForest.decision_function()` on the pinned version, judged by the criteria above.

| # | Case | Construction | Assertion |
|---|---|---|---|
| 1 | Training records | the 360 rows | flags identical to the saved flags and to `predict() == -1`; scores within `SCORE_ATOL` of `decision_function()` and of the saved scores |
| 2 | Random, inside the range | seeded, 5,000 points | flags identical; scores within `SCORE_ATOL` |
| 3 | Out of range | up to 2x the span beyond the range; magnitudes of 1e6 | flags identical; scores within `SCORE_ATOL` |
| 4 | At the thresholds | the first six internal nodes of at least 60 trees, nudged by 0, 1e-12, 1e-9 and 3e-8 each way (2,520 points) | flags identical; scores within `SCORE_ATOL`. The score criterion fails without the float32 cast. |
| 5 | Cutoff boundary | points on each side of the decision discontinuity, found by bisection between the highest-scoring flagged and the lowest-scoring unflagged training record | flags identical to `predict() == -1`; sign agrees; the margin guard holds |
| 6 | Flag rule | synthetic decision values -1e-12, -0.0, 0.0, 1e-12 | strict "below 0": only the first is flagged (a test of the rule itself, not of floating-point agreement) |
| 7 | Repeated values | one record repeated 2,000 times; every training record repeated 5 times | identical rows give bitwise-identical scores; flags identical and scores within `SCORE_ATOL` of `decision_function()` |
| 8 | Batch size | 1, 2, 7, 64, 360, 5,000 and 50,000 rows per call | bitwise-identical results for every batch size; an empty batch returns an empty array |
| 9 | Input type | float64, float32, integer, Fortran-ordered, and pandas-derived arrays | bitwise-identical results |
| 10 | Invalid input | NaN, infinity, wrong column count | `ValueError` from both implementations |

The parity criteria are asserted on the pinned scikit-learn version. On any other version the parity tests are skipped with a message, so a library upgrade cannot fail unrelated pull requests; an upgrade pull request must run them deliberately.

**Other tests.** IQR reproduces 1,074 of 1,074 saved flags (all 44 above the upper fence). The eligibility mask equals the saved assessed status for 360 of 360, and the missing-field counts are 469 (altitude and all velocity components), 242 (velocity only) and 3 (altitude only). Fingerprints and the v1 freeze. Applying the reference never refits and never changes the artifact. The application modules import with scikit-learn blocked (subprocess test).

**Acceptance.** All tests pass on Python 3.11 and 3.12. The dashboard behaves as before. No saved flag, score or status changes.

## 6. WP2: Evidence-linked explanations (size M, depends on WP1)

A new `meteorwatch/explain.py`, so `agent.py` does not grow. `assess_event` and `build_agent_explanation` keep their signatures until the new output is reviewed.

```python
@dataclass(frozen=True)
class RecordId:
    timestamp_gmt: str          # "YYYY-MM-DD HH:MM:SS", the natural key
    source_row: int | None      # 1-based position in the loaded snapshot; snapshot-local, not stable across refreshes

@dataclass(frozen=True)
class Evidence:
    field: str                  # logical name, for example "energy"
    value: object | None        # exactly as read or computed; None means missing, never 0
    unit: str | None            # from a fixed registry: "1e10 J", "kt", "km", "km/s", "log10(1e10 J)", "decision units", "GMT"
    origin: str                 # "record" | "saved" | "reference" | "calculated"
    record_id: RecordId
    source: str                 # CSV column, JSON path in the reference, or the calculation's registered name
    reference_version: str | None   # required for "reference", and for "calculated" values that use the reference
    inputs: tuple[str, ...] = ()    # for "calculated": the evidence fields it used

@dataclass(frozen=True)
class Statement:  text: str; evidence: tuple[Evidence, ...]; kind: str    # "finding" | "limitation" | "next_step"
@dataclass(frozen=True)
class Explanation:
    detector_output: tuple[Statement, ...]; interpretation: tuple[Statement, ...]
    next_steps: tuple[Statement, ...]; human_review: str = "Not recorded"; reference_version: str | None = None
```

**Rules.** A `finding` carries at least one evidence entry. A `limitation` may carry none only if its text is from a fixed whitelist. A `next_step` comes from at most six fixed templates, each tied to a condition and its evidence. If the reference is missing or invalid, explanations fall back to saved results only and say so.

**Tests that prove values, not just presence (R4).** A resolver recomputes each evidence entry independently:

| Origin | Resolver reads | Must equal |
|---|---|---|
| `record`, `saved` | the DataFrame row whose GMT timestamp equals `record_id`, column `source` | `value` (missing equals None) |
| `reference` | the `DetectorReference` at path `source`, version `reference_version` | `value` |
| `calculated` | the registered pure function named by `source`, applied to the resolved `inputs` | `value` (relative tolerance 1e-12) |

Applied over all 1,074 records and every canonical case, the tests also assert: the unit equals the registry unit for that field; `reference_version` equals the loaded reference's version; `record_id` is the record being explained; every number in a statement's text appears, formatted, in that statement's evidence.

**Mutation tests.** Changing an evidence value by 1%, swapping the `record_id`, changing a unit, or changing the reference version must make the resolver tests fail. This proves the tests would catch a wrong value.

**Canonical cases (each a test).**

| Case | Must state | Must not state |
|---|---|---|
| Both flagged | energy against the fence; score against the cutoff; the methods agree | that agreement shows accuracy |
| Baseline only | energy and fence; forest score and that it did not flag | which method is correct |
| Forest only | score margin below the cutoff; the three features; energy inside the fences | that the event is dangerous |
| Neither flagged | energy inside the fences; score at or above the cutoff | that the event is normal or safe |
| Not assessed (three missing-field patterns) | the exact missing fields; the baseline result if energy exists | that "not assessed" means "not flagged" |
| Energy missing | the baseline cannot be applied | any energy-based conclusion |
| Contradictory saved flags | the conflict and both values | a resolution |
| No reference available | numbers are unavailable; saved results shown | fence or cutoff values |

Property tests over all records: no `finding` lacks evidence; no rendered text matches the forbidden-claim patterns (danger, threat, will impact, confirmed, proves, impact site, "normal" about missing data) apart from fixed negated disclaimers.

**Integration.** An "Evidence-linked explanation" expander in chapter 04, with detector output, agent interpretation and human review (*Not recorded*) kept separate, beside the existing briefing. The structured export gains columns **at the end only**; a test proves existing columns and order are unchanged.

## 7. WP3: Coverage over time (size S, depends on PR2 for the shared eligibility rule) (R5)

**Time.** All period assignment uses the GMT timestamps produced by the loader. Timezone-aware input is converted to GMT before use. Labels say GMT and exported columns are named `period_gmt`. A decade is `year // 10 * 10` in GMT.

**Denominator.** Every percentage is `count / n_records`, where `n_records` is the number of records in that period with a valid GMT date. Records with no valid date are reported on a separate "undated" line, so that `sum(n_records) + undated` equals the catalogue total. No percentage uses any other denominator.

**Two different things, never merged.**

| Measure | Definition | Source |
|---|---|---|
| Forest-eligible (computed) | energy, altitude, vx, vy and vz all present | the eligibility function from WP1 |
| Assessed (saved) | the saved `ml_assessed` column | the loaded report |

`ml_assessed` is shown as three counts: true, false and unknown. The panel also shows two reconciliation counts, **eligible but not saved as assessed** and **saved as assessed but not eligible**. On the shipped data both are expected to be 0, and a test pins that. If they are ever not 0, the panel says so instead of choosing one.

**Table columns per period:** `n_records`, with-altitude, velocity-complete, with-location, forest-eligible, saved-assessed true, saved-assessed false, saved-assessed unknown, and the two reconciliation counts, each with its percentage of `n_records`. Empty periods are omitted, not zero-filled.

**Display.** One decimal place. A nonzero value below 0.05% shows as "<0.1%". 0.0% is shown only when the count is 0, and 100.0% only when the count equals `n_records`. Periods with fewer than 10 records show their count.

**Fixed caption.** *Isolation Forest assessment needs altitude and velocity, which were reported far more often in recent years. Detector comparisons across periods are therefore not like-for-like.*

**Measured on the shipped data (pinned by a test).** Records per decade: 1980s 1, 1990s 135, 2000s 344, 2010s 354, 2020s 240. Saved assessed share: 0%, 1%, 15%, 45%, 62%. Altitude present: 0%, 5%, 37%, 70%, 92%.

**Tests.** Values equal `summarise` and the exports; decade boundaries (1999-12-31 23:59:59 GMT versus 2000-01-01 00:00:00 GMT); timezone-aware inputs; undated records reconcile; rounding rules; empty and single-record inputs; a phone-width browser check. The workbook is not changed; the panel offers a CSV download only.

## 8. Pull requests, requirements policy and definition of done

| PR | Scope | Size | Depends on |
|---|---|---|---|
| PR1 | This documentation, and the baseline record. Docs only. | S | none |
| PR2 | WP1a: `features.py`, `iqr.py` and tests | S | PR1 |
| PR3 | WP1b: forest, reference, bundle, build script, CI verify step, parity matrix | M | PR2 |
| PR4 | WP3: coverage panel | S | PR2 |
| PR5 | WP2a: `explain.py`, resolver and mutation tests; no UI | M | PR3 |
| PR6 | WP2b: UI integration, additive export columns, docs | S to M | PR5 |

Review point after PR6: review results, decide on the refresh, report on the D5 investigation. (PR4 now depends on PR2 so that eligibility is defined once.)

### Runtime versus development requirements (R6)

| Item | Policy |
|---|---|
| `requirements.txt` | What the deployed app imports. Phase 2 WP1 to WP3 do not change it. The portable scorer needs only numpy, already listed. |
| `requirements-dev.txt` | Tests and tooling. PR3 proposes exactly one line: `scikit-learn==1.8.0; python_version >= "3.11"`. This change is **not pre-approved** and may be made only after separate explicit approval. Without approval, PR3 must not edit this protected file; agree on an alternative dependency arrangement first. |
| Runtime import rule | No application module imports scikit-learn. A test runs the app modules with the import blocked, and passes even when scikit-learn is absent. |
| Python versions | README says "3.10 or later". CI tests 3.11 and 3.12. The runtime source's syntax is valid for Python 3.8 and later (grammar-checked, 16 files) and uses no newer library features. scikit-learn 1.8.0 itself requires Python 3.11 or later, and affects only the development suite. |
| Open point (decision needed) | "3.10 or later" is a claim no test exercises. Either say "tested on 3.11 and 3.12" in the README, or add a CI job that runs the runtime-only tests on the oldest version you want to support. README is protected, so this plan does not change it. |

**Every pull request must:** pass CI on Python 3.11 and 3.12; keep existing tests green; change no saved flag, score or status; touch no protected file (unless separately approved); update docs; include browser checks for any visible change; and stay under about 400 lines of non-test code.

## 9. WP4: data refresh (gated, not scheduled)

Nothing here is started. If approved at the review point, the design is: an offline script (or manually triggered workflow) fetches NASA/JPL data, stores the raw response verbatim with a manifest, validates it, scores new records with the **frozen v1 bundle** (never by refitting), writes a snapshot, and produces a difference report; a human reviews the pull request. The dashboard reads only committed snapshots and makes no network call. The first deliverable would be a dry run that merges nothing. A dry run is a real refresh session: it makes the same single request sequence and is subject to every limit below. All development and testing uses recorded fixtures, never NASA.

### NASA/JPL Fair Use requirements (R7)

Source: the SSD API Service Fair Use Policy on the SSD/CNEOS API server home page (https://ssd-api.jpl.nasa.gov/), read on 2026-11-08. Paraphrased; the policy text governs, and WP4 must re-read it before implementation, because NASA can change it.

**Design principle.** The refresh asks NASA for the catalogue as rarely as possible: one request sequence per session, at most one session per day, and every result kept and reused.

**Terms used below**

| Term | Meaning |
|---|---|
| Refresh session | One run of the refresh procedure: one local script run, or one workflow run. **Only one refresh session is in progress at a time.** Sessions are sequential, never concurrent. |
| Request sequence | The one data request a session makes to the NASA/JPL API, together with any retry of that same request that is permitted below. Each attempt in the sequence finishes (response, error or timeout) before the next begins. **Attempts are never concurrent.** |
| Retry | A repeat of an attempt that failed in transit. It completes the same single data request; it is not a way to obtain fresher data and is never a second data request. A session makes **at most 3 attempts**: the initial one and up to 2 retries. |
| Eligible transient error | A failure in which **no HTTP response was received from NASA**: a connection timeout, a connection reset, or a failure to connect or to resolve the host. Nothing else is eligible. |
| Stop condition | HTTP **403, 429 or 503**. The request sequence and the session end immediately. These are never retried, and no further request of any kind is made to NASA in that session. |
| Fatal error | Every other failure, including any other HTTP status (for example 400, 405 or 500), an unrecognised `signature.version`, or a malformed or incomplete response. Not retried; the session ends. |

| NASA/JPL policy point | WP4 requirement |
|---|---|
| Limit requests to what is reasonably necessary; avoid frequent, repetitive or redundant requests; cache and reuse results | Refresh is manual only. There is **no scheduled workflow**, no polling and no loop. A session makes one request sequence. The stored raw response is the cache, and a session never asks again for data it already holds. A guard refuses to start a new session within 24 hours of the previous session's first attempt, **whether or not that session succeeded**. The guard has **no override option for live requests**: work that needs data sooner uses the stored raw response. The 24 hours is our own conservative choice, not a NASA number. |
| Only one request at a time | Only one refresh session runs at a time. For workflow runs, a `concurrency` group serialises sessions and does not cancel a run in progress. For local runs, only one person starts a refresh at a time; this is a rule of the procedure and cannot be enforced across machines. Inside a session, requests are strictly sequential: no parallel requests, threads or matrix jobs. |
| Handle errors, rate limits and unavailability by backing off, not repeatedly retrying | Retries happen only after an **eligible transient error**, one at a time, at most 2 per session, waiting at least 60 seconds before the first and at least 120 seconds before the second (our own numbers, not NASA's). A **stop condition (403, 429, 503) is never retried**, and a fatal error is not retried. After a failed session nothing is re-run automatically; the next session may start only after the 24-hour guard. A failed session opens no pull request and changes nothing. |
| Applications must send an application-specific User-Agent with product name, version and contact information | `METEORWATCH/<version> (+<repository URL>; contact: <team contact>)`. The script refuses to run if the contact is not configured. **Open item: the team must supply the contact.** |
| JPL may throttle or block unreasonable or inconsistent use | HTTP 403, 429 and 503 are stop conditions (defined above); never rotate addresses or work around a block. |
| Do not embed the APIs in a website (NASA CORS policy) | The dashboard never calls NASA, from the server or the browser. |
| Formats can change without notice; check the `version` field | Refuse to parse an unrecognised `signature.version`; record it; end the session as a fatal error. |
| No guarantee of indefinite availability; best effort | The dashboard works fully offline from committed snapshots. Tests use recorded fixtures and never contact NASA. |

**Correction to the earlier plan.** The first plan said the API documentation states no rate limit and proposed "a small number of retries with backoff". That was incomplete: the Fair Use Policy above applies, and it supersedes that wording. This revision also defines the single request sequence, which errors may be retried, and which are stop conditions.

Other WP4 parser rules are unchanged from the first plan (read fields by name; all values are strings; zero results changes the response shape; location fields are all present or all null; the timestamp is the only natural key).

## 10. Risks and open items

| Item | Handling |
|---|---|
| Nine additional pending design decisions were referenced during review, but their authoritative list is unavailable | Do not invent or infer them. Recover the source list or create a reviewed decision register with each decision's owner and status before implementing affected scope. D1-D5 above are the only decisions recorded in this plan. |
| Commit SHA and CI status on `main` | Recorded in `PHASE2_BASELINE.md`; re-run the recorder if the PR1 base commit changes before review. |
| scikit-learn upgrades change refit or parity results | The numpy artifact is authoritative; parity tests run on the pinned version only; an upgrade is a deliberate pull request. |
| The recovered settings are not the original | Labelled experimentally reproduced everywhere; investigation continues (section 3). |
| "Reproduced" read as "validated" | Fixed wording in section 3. These tests show the saved results are consistent with a stated recipe. They do not measure whether the detectors are right. |
| README says Python 3.10 or later; no test covers it | Decision in section 8. |
| User-Agent contact for the future refresh | Team to supply before WP4. |
| Files on `main` not read when this was written | The display-table helper module, the CI workflow, the data CSV and the tests folder. PHASE2_BASELINE.md lists what was and was not verified. |
