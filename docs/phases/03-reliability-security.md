# Phase 03 — Reliability, security boundaries, and independent review

**Status:** Review ongoing  
**Type:** Engineering assurance

## Objective

Establish that the prototype behaves predictably within its declared supported surface, rejects unsupported behavior, and communicates its limitations without overstating security properties.

## Scope

- SQL preflight and authorizer behavior.
- Trigger and foreign-key effect accounting.
- Failed-statement rollback semantics.
- SQLite version compatibility and fail-closed paths.
- Trusted schema, fixture trust assumptions, and execution limits.
- Loopback-only server, HTTP validation, static asset allowlist, and security headers.
- Independent code review and regression remediation.

## Current review record

- [Phase 03 Engineering Review 001 — HTTP input validation](../research/phase-03-review-001.md): R-009 is implemented and CI-verified on commit `fcd6f87`; API boundary tests cover media type, JSON shape, Content-Length handling, and request-size rejection. [CI run #51076841719](https://github.com/gopala95970-bot/vyprora/actions/runs/51076841719).

![Phase 03 trust boundary and unsupported effect classes](../../assets/vyprora-phase03-boundary.svg)

## Existing controls

- Trusted synthetic fixture requirement and disposable in-memory execution.
- trusted_schema=OFF runtime requirement.
- SQL, expression, value, trigger-depth, and VM instruction limits.
- Restrictions on maintenance, transaction-control, TEMP, virtual-table, and attachment operations.
- Explicit rejection of unsupported reads, subqueries/CTEs, multi-statement SQL, and REPLACE forms.
- Loopback-only local server binding.
- Strict same-origin CSP and static asset allowlist.
- Ubuntu and Windows CI, including a pinned SQLite runtime check on Ubuntu.

These are prototype controls, not proof of safety against hostile SQL or untrusted schemas.

## Review register

| ID | Finding / question | Status | Required evidence |
|---|---|---|---|
| R-001 | Multi-statement exception handling | Rejected as reviewer false positive after checking sqlite3 error behavior | Runtime reproduction/regression |
| R-002 | SELECT preflight is restrictive | Intentional fail-closed scope restriction | Tests for SELECT-bearing proposals |
| R-003 | SQLite authorizer/version differences | Open compatibility risk | Version matrix and fail-closed tests |
| R-004 | Trigger and rollback effect accounting | Ongoing verification | Targeted tests and code-path review |
| R-005 | Resource limits and hostile-schema boundary | Residual limitation | Threat statement and limit tests |
| R-006 | HTTP and loopback-only surface | Implemented; review ongoing | Server tests and header assertions |
| R-007 | SQLite backup does not copy connection-local foreign_keys PRAGMA | Valid finding; fix and regression test added on follow-up branch | Cascade fixture test proves child-table writes are observed |
| R-008 | Duplicate test function definition masks a duplicate test body | Valid test hygiene finding; duplicate removed on follow-up branch | Unique test-name scan |
| R-009 | JSON media type accepts prefix lookalikes such as application/jsonp | Fixed and CI-verified on `fcd6f87` | Regression tests for application/jsonp rejection and application/json; charset=utf-8 acceptance; [review record](../research/phase-03-review-001.md) |

This is a working register, not a claim that all possible vulnerabilities have been discovered.

## Work queue

### P0 — correctness and fail-closed behavior
- [ ] Audit every path that can return ALLOW and enumerate its assumptions.
- [ ] Verify no supported SQL path bypasses observed read/write scope.
- [x] Preserve the trusted fixture's foreign_keys setting across the in-memory backup and test ON DELETE CASCADE effects.
- [ ] Verify trigger and foreign-key writes are included in policy evaluation across supported cases.
- [x] Add a regression for SQLite OR FAIL partial persistence; the state-diff/budget expectation passed CI (run #51076841719).
- [ ] Verify failed statements cannot leave unreported persisted changes across additional conflict modes.
- [ ] Verify unsupported syntax and SQLite runtime behavior fail closed.
- [ ] Review schema-diff and row-budget calculations for ambiguous primary-key cases.

### P1 — runtime and web surface
- [ ] Confirm resource limits are applied before proposed execution where possible.
- [ ] Confirm fixture trust boundary is prominent in CLI, UI, API, and docs.
- [x] Implement exact application/json media-type matching and regression tests.
- [x] Add coverage for malformed/non-object JSON, missing/invalid Content-Length, and oversized requests.
- [x] Confirm CI for R-009 and the expanded HTTP request-boundary tests (run #51076841719).
- [ ] Review request size, JSON shape, method handling, error paths, and static path allowlist.
- [ ] Verify loopback binding and absence of permissive CORS.
- [ ] Review packaged wheel and clean installation.

### P2 — independent review and remediation
- [ ] Reconcile DeepSeek, Qwen, Claude, and human review notes against current source.
- [ ] Label each item valid, invalid, duplicate, out of scope, or requiring experiment.
- [ ] Add a regression test for every accepted finding.
- [ ] Record residual risks and rationale for deferred findings.
- [ ] Produce a final review summary with commit links and CI evidence.

## Verification

    python -m pytest -q
    python -m vyprora demo
    python -m compileall -q src tests

Record exact commit SHA, Python version, SQLite version, OS, workflow URL, test totals, skips, and demo results.

## Exit criteria

- No unresolved critical/high severity issue within the declared supported surface.
- Every accepted review finding has a fix or justified deferral.
- Every accepted behavior correction has a regression test.
- Current main CI and deterministic demo pass.
- Threat model and README accurately describe residual limitations.
- Independent review report is committed.

## Non-goals

This phase does not turn VYPRORA into a general SQL sandbox, production database gateway, network isolation mechanism, or universal AI-agent safety system.
