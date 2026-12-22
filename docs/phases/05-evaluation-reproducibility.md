# Phase 05 — Evaluation and reproducibility

**Status:** Initial tooling implemented; further validation required  
**Type:** Experimental infrastructure and measurement

## Objective

Make engineering and future research results repeatable, auditable, and appropriately qualified.

## Implemented foundation

- Six deterministic synthetic scenarios.
- CLI human-readable and JSON output.
- Descriptive metric helpers.
- Regression tests.
- Ubuntu and Windows GitHub Actions coverage.
- Ubuntu CI builds and verifies a pinned SQLite 3.55.0 runtime and FTS5.
- Wheel build and packaged UI asset checks.
- Initial protocol v0.1 and related-work review.
- Citation metadata and changelog.

## Work queue

### Reproducible software artifact
- [ ] Verify editable install and wheel install in clean environments.
- [ ] Record package version, commit SHA, Python, SQLite, OS, and dependency versions.
- [ ] Ensure deterministic output across repeated runs where determinism is claimed.
- [ ] Preserve CI run links and test artifacts for release candidates.
- [ ] Verify source distribution and wheel contain required runtime assets.

### Scenario quality
- [ ] Define scenario IDs, fixture provenance, task policy, expected outcomes, and rationale in a versioned manifest.
- [ ] Add scenario coverage for supported effect classes and important failure modes.
- [ ] Check whether scenario pairs differ only in the intended contextual variable.
- [ ] Document scenario limitations; do not treat synthetic coverage as real-world validation.

### Metrics and statistical plan
- [ ] Document each metric's estimand, assumptions, and interpretation.
- [ ] Address participant/item clustering before inferential analysis.
- [ ] Define sample-size and power rationale before a confirmatory study.
- [ ] Predefine missing-data, exclusion, multiple-comparison, and stopping rules.
- [ ] Separate exploratory descriptive results from confirmatory claims.

### Documentation and artifact review
- [ ] Add a reproducibility checklist for each experiment.
- [ ] Add a machine-readable environment manifest to CI artifacts.
- [ ] Verify README and operator-guide commands from a clean checkout.
- [ ] Keep claims and badges tied to current, inspectable evidence.

## Current statistical limitations

Existing metrics are exploratory. Wilson intervals do not adjust for participant/item clustering. The d-prime helper uses an equal-variance normal signal-detection assumption. These calculations are not validated human-performance findings.

## Verification

    python -m pytest -q
    python -m vyprora demo
    python -m vyprora demo --json
    python -m pip wheel . --no-deps --wheel-dir dist

## Exit criteria

- A clean environment can install and run the artifact using documented steps.
- Scenario outcomes and environment metadata are reproducible and versioned.
- CI evidence is attached to the exact commit being evaluated.
- Metrics assumptions and limitations are documented.
- A study-ready analysis plan is drafted before participant data collection.
