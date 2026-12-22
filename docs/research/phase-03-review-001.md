# Phase 03 Engineering Review 001 — HTTP input validation

**Review date:** 2026-12-22  
**Target before remediation:** `main` at `26a5d5ec36e2f10d57e31d374d8c3523104f9c19`  
**Scope:** Static review of the SQLite effects engine, local HTTP boundary, existing security policy, and regression tests.  
**Status:** R-009 fixed and regression-tested; Linux and Windows CI passed on implementation/test commit `fcd6f87`.

> This is an engineering review record, not a security certification. VYPRORA remains a constrained research prototype and must only be used with trusted synthetic fixtures.

## Executive assessment

**Disposition: approve the narrow remediation; keep Phase 03 open.**

The reviewed implementation already contains several important fail-closed controls: a strict route allowlist, loopback-only bind validation, request and SQL byte limits, JSON-object validation, rejection of unexpected fields, exact scenario lookup, static-asset allowlisting, restrictive security headers, SQL preflight restrictions, SQLite authorizer checks, and before/after effect accounting.

One input-validation defect was found at the HTTP boundary: the media-type check used a string-prefix comparison, so invalid lookalike media types such as `application/jsonp` passed the content-type gate. The request body was still parsed as JSON, so this was not demonstrated as a bypass to an `ALLOW` result. It was a protocol-validation defect and a mismatch with the documented JSON-only API contract.

The check has been changed to compare the parsed media-type essence exactly with `application/json`, while accepting valid parameters such as `charset=utf-8`. Regression tests were added for both cases.

## Finding R-009 — JSON media-type prefix lookalikes

**Severity:** Low  
**Category:** HTTP input validation  
**File:** `src/vyprora/web.py`  
**Affected behavior:** `POST /api/evaluate` and `POST /api/compare`

### Evidence

The previous implementation used:

```python
self.headers.get("Content-Type", "").lower().startswith("application/json")
```

This accepts values beginning with that prefix, including `application/jsonp`, even though that is not the `application/json` media type.

### Impact

The API contract says that POST requests must use JSON. Prefix matching accepts a wider set of media-type values than intended. The body parser still parses the request as JSON and the observed issue did not demonstrate an authorization or policy-decision bypass. The defect is therefore recorded as low severity, not as a critical security vulnerability.

### Remediation

The handler now extracts the media-type essence before any optional parameters and requires an exact match:

```python
content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
if content_type != "application/json":
    # Return 415 Unsupported Media Type.
```

### Regression coverage

Targeted HTTP tests were added to `tests/test_web.py`, and a separate effects-engine regression was added to `tests/test_effects.py`:

- `application/jsonp` must return HTTP 415.
- `application/json; charset=utf-8` must be accepted and evaluate the known safe synthetic scenario.
- Malformed JSON and non-object JSON bodies must return HTTP 400.
- Missing or non-numeric `Content-Length` must return HTTP 400.
- A declared request body larger than `MAX_REQUEST_BYTES` must return HTTP 413 before the body is read.
- SQLite `OR FAIL` partial statement effects must be visible in the persisted-state diff and still fail the policy decision when the retained rows exceed the budget.

**Implementation commits:**
- [HTTP media-type validation fix](https://github.com/gopala95970-bot/vyprora/commit/21ae2aac5a821757431b3a482c005d90e653a924)
- [Regression tests](https://github.com/gopala95970-bot/vyprora/commit/223164dcdac84f6ba24d149b3d81b11010cfc851)
- [Phase 03 register update](https://github.com/gopala95970-bot/vyprora/commit/9c9c79f2b5640dfff7ec907986c52bf7398a598b)
- [Expanded HTTP request-boundary tests](https://github.com/gopala95970-bot/vyprora/commit/d727964fc8c1a2ada80d9080884208e141f17acc)
- [SQLite OR FAIL partial-persistence regression](https://github.com/gopala95970-bot/vyprora/commit/fcd6f87f534903ab8ff51ce352050d02d2a77540)

**Verification status:** The MIME-type patch passed CI on commit `223164d`; expanded HTTP request-boundary tests passed on `d727964`; and the SQLite `OR FAIL` partial-persistence regression passed on `fcd6f87`. The complete run on `fcd6f87` passed both `test` (Linux with pinned SQLite 3.55.0 and FTS5) and `windows-compatibility`, including tests, deterministic demo, source compilation, and wheel/UI packaging. [GitHub Actions run #51076841719](https://github.com/gopala95970-bot/vyprora/actions/runs/51076841719). Later commits in this sequence change documentation and SVG assets only; Phase 03 remains open for the broader audit.

## Controls reviewed

| Area | Observation | Review note |
|---|---|---|
| Bind address | `create_server` rejects non-loopback host strings | Local-only boundary; not a remote-service security model |
| Request size | POST body is capped by `MAX_REQUEST_BYTES`; proposed SQL has a separate 1 MB cap | Keep both limits covered by regression tests |
| JSON structure | The API requires a JSON object and rejects unexpected fields | Supports a narrow request schema |
| Scenario selection | Scenario and pair IDs are resolved against the static catalog | No client-supplied fixture DDL is accepted by these routes |
| Static assets | Only the named packaged JavaScript and CSS assets are served | No arbitrary filesystem path is constructed from the request |
| Browser headers | CSP, frame denial, no-sniff, no-referrer, and no-store headers are set | Continue checking these in tests |
| Evaluation failures | Unexpected exceptions at the HTTP boundary return 500 and do not produce an `ALLOW` report | Failure is kept distinct from policy approval |
| SQL surface | SELECT-bearing proposals, CTE/query forms, REPLACE, VACUUM, and maintenance commands are rejected | Deliberately narrow; not a general SQL parser or sandbox |
| SQLite runtime | `trusted_schema=OFF`, runtime limits, authorizer checks, and version gates are applied | Trusted fixture SQL remains mandatory |
| Effects accounting | Trigger/foreign-key effects and failed-statement state diffs have targeted regression tests | Expand paired scenarios and edge-case coverage before research claims |

## Residual risks and open work

The following are not claimed as fixed by R-009:

1. **Trusted schema boundary:** fixture DDL and triggers remain trusted input. Runtime limits do not make hostile schema preparation safe.
2. **Preparation-time work:** the SQLite VM progress handler bounds execution work, not every possible prepare-time cost.
3. **Local service availability:** the HTTP server is loopback-only and unauthenticated by design. It is not intended for multi-user or remote deployment.
4. **Effect-model scope:** filesystem, network, external service, application-level, cross-database, and general operating-system effects are not modeled.
5. **SQLite compatibility:** trigger/view read-observer behavior depends on the documented minimum SQLite version and must keep failing closed on older runtimes.
6. **Effect estimates:** no-primary-key row diffs remain estimates; the report must preserve that uncertainty rather than imply exact row identity.

## Next Phase 03 work

- [ ] Verify the new tests on the current `main` CI run.
- [ ] Audit every code path that can return `ALLOW`, including unusual supported DML and schema operations.
- [ ] Expand trigger and foreign-key cases with paired expected-effect assertions.
- [ ] Review statement failure modes and confirm persisted-state diffs remain correct for partial-failure behavior.
- [ ] Review HTTP request handling, concurrency/resource limits, and method/error behavior as a documented local-only surface.
- [ ] Reconcile independent review notes against the current integrated source and classify each item.
- [ ] Publish the final Phase 03 review summary only after evidence and residual risks are recorded.

## Decision

R-009 is implemented with regression coverage and passed on both CI jobs in run #51076841719. **Phase 03 remains in progress** until the remaining P0/P1 items have evidence-backed dispositions.
