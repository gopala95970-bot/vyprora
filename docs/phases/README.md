# VYPRORA phase execution index

This directory is the source of truth for phase-by-phase planning, engineering work, analysis, evidence, and exit decisions.

## Execution rules

1. Work from the lowest-numbered phase with an unmet exit criterion.
2. Keep implementation status separate from research validity.
3. Link material changes to commits, tests, CI runs, reproducible examples, or primary sources.
4. Record unresolved issues; do not turn assumptions into facts.
5. Reopen a phase when its scope, threat assumptions, or evidence materially changes.
6. Do not recruit participants or collect human-subject data without applicable ethics, institutional, consent, and privacy review.

## Phase status

| Phase | Focus | Status | Workspace |
|---|---|---|---|
| 01 | Research foundation and problem framing | Initial foundation complete | [Phase 01](01-research-foundation.md) |
| 02 | Deterministic SQLite effects engine | Implemented | [Phase 02](02-effects-engine.md) |
| 03 | Reliability, security boundaries, independent review | Review ongoing | [Phase 03](03-reliability-security.md) |
| 04 | Local Effects Observatory and operator workflow | MVP implemented | [Phase 04](04-effects-observatory.md) |
| 05 | Evaluation, metrics, reproducibility, CI | Initial tooling implemented | [Phase 05](05-evaluation-reproducibility.md) |
| 06 | Human validation, findings, research release | Not started | [Phase 06](06-validation-release.md) |

## Current execution queue

**Latest Phase 03 record:** [Engineering Review 001 — HTTP input validation](../research/phase-03-review-001.md). R-009 is fixed and CI-verified, including expanded request-boundary and SQLite OR FAIL regression tests; see [run #51076841719](https://github.com/gopala95970-bot/vyprora/actions/runs/51076841719).

![Phase 03 trust boundary](../../assets/vyprora-phase03-boundary.svg)

### Priority 1 — Phase 03
- [ ] Re-run tests and deterministic demo on current main.
- [ ] Audit every path that can return ALLOW.
- [ ] Verify trigger and foreign-key effects are included in policy evaluation.
- [x] Add an explicit SQLite OR FAIL partial-persistence regression; verified on CI run #51076841719.
- [ ] Verify failed statements cannot leave unreported persisted changes.
- [ ] Verify unsupported SQL and older SQLite behavior fail closed.
- [ ] Review resource limits, trusted-schema handling, loopback binding, CSP, and HTTP validation.
- [ ] Reconcile external review comments against actual source.
- [ ] Add regression tests for accepted findings.
- [ ] Publish an engineering review report with severity, evidence, remediation, and residual risk.

### Priority 2 — Phase 05
- [ ] Define a versioned scenario manifest and fixture provenance.
- [ ] Verify clean install and wheel install.
- [ ] Record exact commit, Python, SQLite, OS, and dependency versions.
- [ ] Separate exploratory metrics from confirmatory analysis.
- [ ] Document clustering, sample-size, power, missing-data, and multiple-comparison considerations.

### Priority 3 — Phase 06 preparation
- [ ] Refine the protocol and evidence-matched control condition.
- [ ] Define eligibility, randomization, counterbalancing, outcomes, and exclusions.
- [ ] Obtain applicable ethics approval before recruitment or data collection.
- [ ] Prepare a versioned analysis plan.

## Standard phase record

Every phase maintains: objective, scope, baseline commit/runtime, work items, analysis and alternatives, verification evidence, risks, exit criteria, and a decision log.

## Status vocabulary

- **Not started:** no work has begun.
- **Planned:** scope is defined; implementation is not complete.
- **In progress:** active work exists; exit criteria remain unmet.
- **Implemented:** a working engineering deliverable exists; review may remain.
- **Review ongoing:** implementation exists and is undergoing independent review.
- **Complete:** all stated exit criteria are met and evidence is linked.

Never use complete as a synonym for merged, implemented, or tests passing.


## Integration baseline

- **Main merge commit:** 4ab0a662e2fb77f373dbd97f5397dd300981547e
- **Merged implementation PR:** [PR #5](https://github.com/gopala95970-bot/vyprora/pull/5)
- **Integrated project README:** [README.md](../../README.md)
- **Pre-integration implementation CI:** [GitHub Actions run #50151357915](https://github.com/gopala95970-bot/vyprora/actions/runs/50151357915) — Ubuntu: 67 passed; Windows: 66 passed, 1 skipped; deterministic demo: 6/6 matched.
- **Post-integration verification:** a fresh CI run on the current main commit is required; do not treat the earlier run as verification of later documentation/integration commits.
