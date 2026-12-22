# Phase 04 — Local Effects Observatory

**Status:** MVP implemented  
**Type:** Operator interface and local API

## Objective

Provide a local browser-based operator interface for the deterministic engine and matched-context comparisons without collecting participant data or exposing a remote service.

## Implemented capabilities

- Start with python -m vyprora serve; optional local port selection.
- Loopback-only binding.
- Scenario discovery and single-scenario evaluation.
- Matched-pair comparison using byte-identical SQL.
- Side-by-side neutral Context A / Context B reports.
- JSON API for health, scenarios, evaluation, and comparison.
- Packaged HTML, CSS, and JavaScript assets.
- Strict same-origin Content Security Policy and static asset allowlist.
- No persistent database, SQL storage, credentials, telemetry, or participant-decision collection.

## API surface

| Method | Route | Purpose |
|---|---|---|
| GET | /api/health | Health and local scope |
| GET | /api/scenarios | Synthetic scenario catalogue |
| POST | /api/evaluate | Single evaluation |
| POST | /api/compare | Matched-context comparison |

## Key implementation locations

- src/vyprora/web.py — local HTTP server and API.
- src/vyprora/static/index.html — browser structure.
- src/vyprora/static/app.js — client behavior.
- src/vyprora/static/styles.css — interface styles.
- tests/test_web.py — HTTP and security-header regression tests.

## Analysis and limitations

The Observatory is an operator/demo interface, not a blinded participant-study platform. Descriptive scenario labels may reveal expected outcomes. It is unauthenticated because it is intended for a single local operator; the service must not be exposed to a network.

## Work items

- [x] Implement loopback-only local server.
- [x] Implement health and scenario routes.
- [x] Implement evaluate and compare routes.
- [x] Add browser UI and packaged assets.
- [x] Add CSP and static asset allowlist.
- [x] Add HTTP regression tests.
- [ ] Conduct accessibility and usability review.
- [ ] Add operator screenshots and a demo walkthrough after UI review.
- [ ] Re-verify wheel install and API behavior on current main.

## Exit criteria

The MVP is implemented. Close this phase after Phase 03 confirms the security boundary and Phase 05 confirms clean-install and packaged-asset reproducibility.
