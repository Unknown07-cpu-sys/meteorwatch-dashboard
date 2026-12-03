"""Reproducible detector building blocks for METEORWATCH (Phase 2, WP1).

Contents so far (PR2):
  * ``features``: the one shared definition of speed, log10 energy and
    Isolation Forest eligibility.
  * ``iqr``: the IQR baseline as reusable, testable code.

Both detectors only ever *select records for human review*. A flag is not a
danger label, and an unflagged record is not certified safe.

Provenance: the settings used here were recovered by experiment and reproduce
the saved flags. They stay labelled "experimentally reproduced" until a
primary source confirms the original methodology.
"""
