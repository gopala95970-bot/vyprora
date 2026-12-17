# VYPRORA Architecture

## Purpose

VYPRORA is a research prototype for making the database effects of AI-agent actions observable and reviewable. Its current vertical slice is deliberately narrow: one SQL write action, a trusted synthetic SQLite fixture, an explicit task policy, and a deterministic ALLOW/BLOCK report.

The repository contains a local operator console, a Python API, a command-line interface, six deterministic scenarios, descriptive scoring helpers, tests and a pinned-runtime CI workflow.

## Runtime flow

1. **Scenario definition** — `scenarios.py` supplies trusted fixture SQL, one proposed action, a task policy and an expected label used only by the deterministic demo.
2. **Preflight** — `effects.py` rejects oversized SQL, unsupported maintenance commands, SELECT-bearing actions, CTEs and REPLACE statements before the proposed action is prepared.
3. **Fixture setup** — the trusted schema is created in an in-memory baseline. TEMP and virtual-table fixtures are rejected. Trigger/view SELECT or CTE syntax requires SQLite 3.54.1 or newer.
4. **Isolation** — the baseline is backed up to a disposable in-memory connection. Proposed SQL never runs against a persistent application database.
5. **Observation** — SQLite authorizer callbacks observe main-database reads and DML writes during supported write statements, including trigger activity. Separate read/write allowlists are checked.
6. **State comparison** — tables and schema objects are inspected before and after execution. SQLite's connection change counter is used for the global successful-DML row budget; failed statements use persisted state differences.
7. **Decision** — a report is ALLOW only when execution succeeds and the supported observed effects satisfy the declared task policy. Otherwise it is BLOCK.
8. **Presentation** — the CLI emits human-readable or JSON output. The local Effects Observatory presents a report or runs the same proposed SQL against both matched trigger contexts side by side.

## Components

| Component | Responsibility |
|---|---|
| `effects.py` | Policy model, preflight, SQLite configuration, authorizer, state diff and decision report |
| `scenarios.py` | Trusted, deterministic synthetic test fixtures |
| `cli.py` | Demo and local-server commands |
| `web.py` | Loopback-only HTTP server and JSON endpoints |
| `static/index.html` | Browser-based Effects Observatory |
| `metrics.py` | Descriptive confusion metrics for future study data |
| `tests/` | Regression tests for simulator, packaging boundary and local API |
| `.github/workflows/ci.yml` | Python 3.12 tests against pinned SQLite 3.55.0 with FTS5 |

## Trust boundaries

- Fixture SQL and schema are trusted inputs. Untrusted fixture DDL is outside the threat model.
- Proposed SQL is limited to one supported statement and runs only on a disposable in-memory clone.
- The application UI can select only known fixtures. A proposed SQL override changes the action but not the trusted fixture or policy.
- The HTTP service binds only to loopback addresses. It is not an authenticated remote endpoint. Its paired-comparison API exposes reports, not the expected reference labels.
- The browser console does not persist actions or review decisions. Request logging does not include SQL payloads. Static UI assets are allowlisted and served from the package; the content-security policy does not permit inline scripts or styles.
- The tool does not connect to production databases, credentials, networks or operating-system services.

## Decision semantics

`ALLOW` means only that the supported statement completed and the observed effects conformed to the selected synthetic policy. `BLOCK` may mean a policy violation, an unsupported construct, a failed execution, or a configured limit. Consumers should inspect `violations`, `error`, and `execution_succeeded`, not interpret the decision string in isolation.

## Explicit unsupported surface

- Standalone reads, subqueries, CTEs and any proposed SQL containing SELECT.
- Every REPLACE form; SQLite's change counter omits implicit conflict deletes and state diffs can undercount same-primary-key replacement.
- TEMP schema objects, virtual tables, ANALYZE, REINDEX, VACUUM and VACUUM INTO.
- General hostile-schema preparation, arbitrary extension modules, application-output data exfiltration, network/file-system effects, external transactions and side effects outside the modeled SQLite main database.
- Universal row-by-row attribution. Per-table diffs without a stable primary key can describe one update as a deletion plus insertion. The global successful-DML budget is separately measured through SQLite's connection change counter.

This boundary is a research constraint, not a security guarantee.
