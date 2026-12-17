# Engineering Review Remediation 001

**Status:** Implementation pass on `fix/oracle-scope-sqlite-hardening`; draft only.  
**Base:** PR #3 head `d5647cdbf48e39c106fe47dffbfc1b8a0ca3e129`.  
**Scope:** Resolve substantiated findings from independent DeepSeek and Qwen reviews. This document is not a security certification.

## Disposition summary

| Finding | Review source | Disposition |
|---|---|---|
| Standalone SELECT could receive ALLOW without changing state | Qwen | Fixed by rejecting standalone reads, SELECT-bearing SQL, VALUES, EXPLAIN and CTE action forms before execution. Supported DML read accesses are observed and policy-checked. |
| Trigger reads could expose out-of-scope table context | Qwen / DeepSeek | Addressed with SQLITE_READ observation for supported DML; trigger/view query fixtures fail closed on SQLite older than 3.54.1. Tests run on SQLite 3.55.0 in CI. |
| INSERT...SELECT authorizer bypass | DeepSeek | Proposed statements containing SELECT are rejected; trigger/view fixtures containing SELECT/CTE require patched SQLite. |
| RIGHT/FULL JOIN USING authorizer bypass | DeepSeek | Those query forms are outside the supported action surface; trigger/view query fixtures fail closed on older SQLite. |
| trusted_schema default ON | DeepSeek | Both connections set and verify `PRAGMA trusted_schema=OFF`; recursive triggers are explicitly enabled. |
| No-primary-key row delta overcounts one UPDATE | Qwen | Global budget now uses SQLite `total_changes`; the per-table state diff remains a conservative 2-row estimate because the update cannot be paired without a stable key. README documents the distinction. |
| `sqlite_schema` unavailable on older SQLite | Qwen | Replaced with the compatible `sqlite_master` alias. |
| `set_authorizer(None)` incompatible with Python 3.10 | Qwen | Not applicable: project requires Python >=3.11, where passing None to disable the authorizer is supported. Retained and covered by runtime contract. |
| Trigger recursion / prepare-time trigger-chain resource use | DeepSeek | Adds a configurable trigger depth limit, a hard maximum of 100, SQL/expression/value limits and a fixture trigger-count ceiling. These reduce exposure but do not make untrusted schema safe; fixture SQL remains trusted. |
| Virtual-table and maintenance side effects | Engineering follow-up | Virtual-table fixtures and create/drop operations, ANALYZE, REINDEX and VACUUM/VACUUM INTO are rejected because their module/planner effects are outside the current main-table state model. |
| Failed statement change-counter inflation | Engineering follow-up | Failed statements use persisted before/after state diffs for the global budget because SQLite total_changes can include trigger writes rolled back by ABORT. A regression test covers this case. |
| Filesystem output via VACUUM INTO | Engineering follow-up | VACUUM and VACUUM INTO are rejected before SQLite execution because VACUUM INTO can create an external database file from the in-memory clone. A tmp_path test verifies that no output file is created. |
| Known RIGHT/FULL JOIN USING authorizer bypass query shapes | DeepSeek / engineering follow-up | Added regression cases for both forms, plus INSERT...SELECT; proposed query-bearing actions are rejected before prepare on every runtime.
| Schema action incorrectly conflated with DML table scope | Engineering follow-up | Separated SQLite schema authorizer events from DML table-write observations. Schema mutations are governed by schema policy and before/after schema diff. |
| Missing UPSERT, REPLACE, zero-row and budget-boundary tests | Qwen / DeepSeek | UPSERT, zero-row and budget-boundary cases are tested. All REPLACE forms are now rejected before execution because total_changes omits implicit conflict deletes and same-primary-key state diffs can undercount replacements. |
| Schema complexity could confound human experiment | Qwen / DeepSeek | Protocol now requires matched schema complexity and equivalent trigger visibility, and identifies schema-comprehension difficulty as a validity threat. |
| d-prime/Wilson assumptions and clustering | DeepSeek | Metrics docstrings and output warning state that Wilson intervals do not adjust for participant/item clustering and exploratory d-prime assumes equal-variance normal signal detection. |
| Prior art omissions | DeepSeek | Added sql-write-gate, sql-steward and sql-guard as adjacent implementation tools, clearly distinguished from papers. |

## Current supported behaviour

- One proposed action statement is executed against an in-memory copy of a trusted synthetic fixture. SELECT-bearing statements, subqueries and all REPLACE forms are rejected before execution; flat multi-row VALUES DML and UPSERT remain supported.
- Standalone reads and SELECT-bearing actions are rejected. The prototype does not offer a general read-query authorization or data-loss-prevention feature.
- For supported write statements, authorizer observations record main-database table reads and DML writes, including accesses made by triggers. Separate read/write scopes are evaluated.
- Fixture triggers/views containing SELECT or CTE syntax require SQLite >=3.54.1; older runtimes fail closed for those fixtures. CI builds SQLite 3.55.0 from the official source archive and checks its SHA3-256 before building.
- Both in-memory connections set and verify `trusted_schema=OFF`; recursive triggers are enabled and trigger depth is bounded.
- Global row-change budget uses SQLite's connection change counter for supported successful DML, including trigger and foreign-key DML. All REPLACE forms fail closed before execution because the counter excludes implicit conflict deletes and state diffs can undercount same-primary-key replacement. UPSERT remains supported. Schema changes use a conservative state-diff correction. Failed statements use persisted before/after diffs because the counter can include trigger writes rolled back by ABORT. Per-table no-PK diffs remain ambiguous.
- Virtual-table fixtures and virtual-table DDL, ANALYZE, REINDEX and VACUUM/VACUUM INTO are rejected because their effects are not represented in the current main-table row/schema model; VACUUM INTO can also write a file.
- Regression tests cover the two documented JOIN USING read-authorizer bypass shapes and INSERT...SELECT; all are rejected as unsupported read/query forms before SQLite prepares the proposed statement.
- `ALLOW` means only that the observed supported write effects conformed to the explicit synthetic task policy. It is not a universal safety verdict.

## Verification performed locally

Environment: Python 3.13.5 with SQLite 3.46.1.

- `python -m pytest -q`: 39 passed, 1 skipped.
- The single local skip requires SQLite >=3.54.1 to verify trigger SELECT read authorization; the old-runtime fail-closed test passes on the local runtime. FTS5 is not enabled in the local linked SQLite 3.46.1 build, so its module-specific fixture test skips locally; CI explicitly enables FTS5 and runs that test successfully.
- `python -m vyprora demo`: 6/6 scenarios matched.
- `python -m compileall -q src tests`: passed.

The local test environment uses Python 3.13.5 / SQLite 3.46.1, so the positive trigger-SELECT authorization test is skipped by design; the older-runtime fail-closed test passes. The latest local run after the VACUUM and authorizer-pattern tests reports 39 passed, 1 skipped, the deterministic demo 6/6, and compileall success. GitHub Actions run [50145655669](https://github.com/gopala95970-bot/vyprora/actions/runs/50145655669) built SQLite 3.55.0 with FTS5 enabled and passed **40 tests with no skips**, matching all 6/6 deterministic demo scenarios. This run logged Python sqlite3 runtime 3.55.0; a new CI step now checks the loaded shared-library path under the build prefix and creates an FTS5 virtual table.

## Local application surface

Version 0.2.0 adds the loopback-only Effects Observatory. It uses only the Python standard library, serves a packaged browser interface, exposes health/scenario/evaluation endpoints, and does not persist SQL or reviewer decisions. The UI omits expected labels to avoid priming a reviewer. It is an operator/demo console only; it is not a remote service or approved human-subject study platform.

## Remaining limitations / not claimed fixed

1. This remains a constrained research harness, not a hostile-SQL sandbox or production authorization boundary.
2. The VM progress handler does not bound all SQLite preparation-time work. Trigger-count and engine limits are mitigation only; trusted fixture SQL/schema remains mandatory.
3. No standalone SELECT, CTE, INSERT...SELECT, or query-bearing proposed statement is supported.
4. REPLACE conflict-delete accounting is not treated as reliable. Every proposed REPLACE form is rejected before execution; UPSERT remains supported. Per-table no-primary-key reporting remains an estimate and is not the global successful-DML budget. Failed statements use persisted-state diffs to avoid counting rolled-back trigger changes.
5. TEMP schema objects, virtual tables, ANALYZE and REINDEX remain unsupported and are rejected.
6. No network, filesystem, external-service, application output or cross-database side effects are modeled.
7. No human-subject study has been run. The protocol is not preregistered or ethics-approved.
8. Prior-art review remains focused and non-systematic; no novelty claim is made.
