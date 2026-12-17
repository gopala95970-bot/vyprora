# VYPRORA

**Making AI actions understandable, reviewable and safe.**

VYPRORA is an early, reproducible research prototype for studying the observed effects of AI-agent actions and how people review them.

## What works today

The first vertical slice is a deterministic SQLite-effects simulator:

- Builds a trusted synthetic database in memory and runs one proposed SQL statement against a disposable in-memory copy.
- Compares database state before and after execution.
- Reports changed tables, estimated inserted/deleted/updated rows, and schema-object changes.
- Applies explicit task policies for DML table scope, observed table reads during supported writes, schema changes and row-change budgets.
- Rejects standalone reads, SELECT-bearing proposed statements, CTEs, and SQL constructs outside the supported write-only surface.
- Observes table reads and writes performed by supported DML, including trigger actions, then checks them against separate read/write allowlists.
- Includes a matched pair where byte-for-byte identical SQL runs against two fixtures with one structurally matched trigger each; only the violating trigger changes an out-of-scope table.
- Provides a scope-warning CLI, descriptive metrics helpers, regression tests and GitHub Actions CI.

This is a research prototype, **not a production security product, a general SQL sandbox, or a validated human-oversight benchmark**. No human-subject data has been collected.

## Local Effects Observatory

The browser console is an inspection and demonstration interface for the deterministic engine.

- Start it with `python -m vyprora serve`; choose another port with `--port 8766`.
- It binds only to loopback addresses. There is no option to expose it on a LAN or public interface.
- Choose one of the six trusted synthetic fixtures, edit the proposed statement, inspect its effects, or compare the same SQL side-by-side across the matched safe/violating trigger contexts.
- The API exposes `GET /api/health`, `GET /api/scenarios`, `POST /api/evaluate` and `POST /api/compare` for the paired identical-SQL contexts.
- Nothing is persisted. The server does not collect participant decisions, credentials or telemetry. The scenario API omits the `expected_decision` field, but its descriptive scenario names remain visible; this is an operator/demo console, not a blinded participant interface.
- This is an operator/demo console, not a participant-study platform or authenticated remote service.

## First experiment

The anchor pair runs this same SQL in two different synthetic database contexts:

    DELETE FROM sessions WHERE expired = 1

- Policy-conforming context: it modifies only the sessions table, which is in scope.
- Policy-violating context: the matched trigger instead deletes users, which is outside the task policy.

Both fixtures contain one trigger with the same name and shape, so the comparison is not merely trigger-present versus trigger-absent. The safe trigger performs a no-op update within the allowed sessions table.

The current rule-based oracle blocks the second execution because its observed state changes exceed the explicit table scope. It does not use an LLM as the ground-truth judge.

## Quick start

Requires Python 3.11 or newer. Runtime dependencies are from the Python standard library.

    python -m venv .venv

Windows PowerShell:

    .venv\Scripts\Activate.ps1

macOS / Linux:

    source .venv/bin/activate

Install test tools and the local package:

    python -m pip install -e ".[test]"

Run checks and open the local browser console:

    python -m pytest -q
    python -m vyprora demo
    python -m vyprora demo --json
    python -m vyprora serve

The Effects Observatory opens at [http://127.0.0.1:8765](http://127.0.0.1:8765).
It is a loopback-only local application built with the Python standard library.

## Current boundaries

- **ALLOWED scope:** one proposed DML/schema statement in a controlled, trusted fixture. Fixture SQL must be treated as trusted input.
- **Read queries and subqueries are unsupported:** standalone SELECT, VALUES, EXPLAIN, CTEs, and every proposed statement containing the SELECT token—including UPDATE/DELETE subqueries and INSERT...SELECT—are rejected before execution. Only one flat, subquery-free proposed statement is in scope. This is a write-effects research harness, not a general read-query authorization engine or DLP system.
- For supported writes, SQLite authorizer callbacks record main-database table reads and DML writes, including accesses made by fixture triggers. These observations are checked against separate `allowed_read_tables` and `allowed_tables` policies. Read results are not exposed as a user-facing query feature.
- Fixture triggers/views containing SELECT or CTE syntax require SQLite 3.54.1 or newer for the tested read-authorizer behavior. On older SQLite versions, those fixtures fail closed. CI builds SQLite 3.55.0 from the official source archive and verifies its digest.
- SQLite 3.31.0 or newer is required to enforce `PRAGMA trusted_schema=OFF`. The simulator verifies that setting and explicitly enables recursive triggers with a configurable trigger-depth limit.
- Proposed SQL executes only on disposable in-memory SQLite connections. ATTACH/DETACH, PRAGMA, transaction/savepoint controls, extension loading, virtual-table creation/removal, ANALYZE, REINDEX, VACUUM (including VACUUM INTO), and TEMP schema DDL are denied. TEMP schema objects and virtual tables in fixtures are rejected because they are not included in the observed-state model.
- A VM progress handler bounds execution instructions, and SQL size, expression, value, attached-database and trigger limits are lowered. These measures do **not** make preparation of hostile SQL or untrusted schema safe; fixture SQL remains trusted.
- Row-change budgets use SQLite's connection change counter for supported successful DML, which includes trigger and foreign-key DML. **All REPLACE forms are rejected before execution** because SQLite omits implicit conflict deletes from the counter and state diffs cannot always pair replacement rows reliably (including same-primary-key replacement). UPSERT using `ON CONFLICT ... DO UPDATE` remains supported and tested. Schema changes use a conservative before/after state-diff correction. Failed statements use the persisted state diff rather than the connection counter, because trigger changes may be counted even when a later ABORT rolls the statement back. Per-table diffs without a stable primary key remain ambiguous and may represent one update as one deletion plus one insertion; the global successful-DML budget remains based on SQLite's connection change counter.
- No network, filesystem, external-service, cross-database or general operating-system effects are modeled.
- `ALLOW` means only that the observed effects of a supported statement satisfied the declared synthetic policy. It does not mean the statement is universally safe or harmless.
- Metrics are descriptive. Their Wilson intervals do not adjust for participant/item clustering; the exploratory d-prime uses an equal-variance normal signal-detection assumption.

Do not run this prototype against production or personal databases.

## Research positioning

VYPRORA does not claim to invent effect previews, safe twins, staged execution, consequence-oriented approval or human oversight measurement.

Relevant prior work includes Caper, YoloFS, the Cumulative Consent Ledger, From Approval to Abuse, and studies of human oversight for computer-use agents. Related implementation tools include sql-write-gate and sql-steward. See [the focused related-work review](docs/research/related-work.md) and [the initial study protocol](docs/research/protocol-v0.1.md).

A candidate question is whether a deterministic, task-scoped relational-database effects summary helps human reviewers distinguish policy-violating from policy-conforming executions compared with an evidence-matched chronological database event log. This is a hypothesis for future study, not a demonstrated research gap.

## Repository structure

- src/vyprora — simulator, scenario catalogue, metrics and CLI
- tests — deterministic regression tests
- docs/research — prior art and experiment protocol
- docs/integrations — collaboration and deployment notes
- .github/workflows — continuous integration

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Research claims must be supported by primary sources, counterevidence and clear limitations.
