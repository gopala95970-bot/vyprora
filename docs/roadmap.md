# VYPRORA Roadmap

## Delivered in v0.2.0 — local research MVP

- Deterministic SQLite write-effects simulator on disposable in-memory copies.
- Task-specific read and write scopes, schema-change policy and row-change budget.
- Trigger-aware authorizer observations for the supported write surface.
- Fail-closed preflight for reads, SELECT/subqueries, CTEs, maintenance commands and REPLACE.
- Trusted-fixture, trigger-depth, SQL-size and VM execution limits.
- Six synthetic scenarios, including identical SQL with different trigger consequences.
- CLI demo with JSON output.
- Loopback-only browser Effects Observatory with single-action preview and side-by-side matched-context comparison; JSON API and no persistence.
- Descriptive metrics helpers and a research protocol that states validity threats.
- Regression tests and CI pinned to SQLite 3.55.0 with loaded-library and FTS5 checks.

## Next engineering milestones

1. **API contract v1** — versioned request/response schemas, stable error codes and compatibility tests.
2. **Evidence provenance** — bind each displayed effect claim to a specific SQLite authorizer event or before/after state comparison.
3. **Scenario authoring** — declarative, validated scenario files with independent ground-truth review and fixture complexity checks.
4. **Alternative evidence displays** — evidence-matched chronological log and grouped effects-summary presentations generated from the same observed facts.
5. **Reproducible study export** — opt-in, pseudonymous local export after institution-specific approval; no collection by default.
6. **Study readiness** — matched item bank, manipulation checks, simulation-based power analysis, preregistration and ethics review before recruitment.
7. **Agent integration** — a review-only adapter that accepts a proposed action and returns evidence; never auto-executes or approves external actions.

## Explicit non-goals for this prototype

- A general-purpose SQL firewall or hostile-SQL sandbox.
- Authorization for production databases.
- Network, filesystem, shell, browser or arbitrary tool-call effect modeling.
- Automatic approval or execution of agent actions.
- Claims that the effects summary improves human decisions before a suitable study is run.

The project should expand only when each new action class has an observation model, a threat model, reference tests and documented blind spots.
