# Phase 02 — Deterministic SQLite effects engine

**Status:** Implemented  
**Type:** Core engineering

## Objective

Execute one supported proposed statement against a disposable copy of a trusted synthetic SQLite fixture, observe supported database effects, and evaluate them against an explicit task policy.

## Implemented capabilities

- In-memory synthetic fixtures and disposable working copies.
- Before/after database-state comparison.
- Effect reports with changed tables, estimated row deltas, schema changes, execution status, and policy violations.
- Separate policy scopes for supported table reads and writes.
- Trigger-aware observation for supported DML.
- Schema-change and row-change budget checks.
- Deterministic rule-based policy oracle.
- Six synthetic demo scenarios and CLI output, including JSON.

## Key implementation locations

- src/vyprora/effects.py — execution, observation, effect accounting, policy evaluation.
- src/vyprora/scenarios.py — trusted fixtures and scenario catalogue.
- src/vyprora/cli.py — command-line interface.
- tests/test_effects.py — core regression coverage.

## Supported surface and restrictions

The engine intentionally supports a narrow, flat, subquery-free proposed statement surface. Standalone reads, SELECT-bearing proposed statements, CTEs, arbitrary multi-statement SQL, and every REPLACE form are rejected. UPSERT with ON CONFLICT DO UPDATE is supported and tested.

Trusted fixture SQL/schema is mandatory. The simulator does not model network, filesystem, external-service, cross-database, or general OS effects.

SQLite 3.31.0+ is required for trusted_schema=OFF. Trigger/view fixtures relying on SELECT/CTE read-authorizer behavior require SQLite 3.54.1+; older runtime behavior must fail closed.

## Verification

Run from the repository root:

    python -m pytest -q
    python -m vyprora demo
    python -m vyprora demo --json

PR #5 CI reported 67 passed on Ubuntu with SQLite 3.55.0 and 66 passed / 1 skipped on Windows stock SQLite, with 6/6 deterministic scenarios matched on both platforms. Re-run CI on the integrated main commit before treating those figures as current verification.

## Analysis and unresolved questions

- State diffs without stable primary keys can be ambiguous at the per-table row classification level.
- SQLite's change counter has specific semantics; REPLACE is rejected rather than approximated.
- Failed statement effects require persisted-state analysis because counters may include work later rolled back.
- Authorizer behavior varies by SQLite version; compatibility must remain explicit and tested.
- The engine is not a hostile-SQL sandbox.

## Work items

- [x] Implement disposable synthetic SQLite execution.
- [x] Implement supported effect observation and policy checks.
- [x] Add deterministic scenarios and CLI.
- [x] Add regression tests for core effect accounting.
- [ ] Re-run and archive test/demo evidence against current main.
- [ ] Add regression cases for every accepted Phase 03 review finding.

## Exit criteria

Core engine implementation is in place. Keep Phase 02 open for regression additions required by Phase 03; do not expand the supported SQL surface without separate threat analysis and tests.
