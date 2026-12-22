# VYPRORA

**Making AI actions understandable, reviewable and safe.**

VYPRORA is an open-source research project exploring how people can review the consequences of AI-agent actions before those actions are trusted or approved.

The central idea is simple: instead of showing only what an agent *said* it would do, show the observable effects of its proposed action and compare those effects with an explicit task policy.

> **Project status:** research prototype / local MVP in active review. The expanded implementation is currently available on the [PR #5 development branch](https://github.com/gopala95970-bot/vyprora/tree/fix/oracle-scope-sqlite-hardening). The default `main` branch is the project landing page; the implementation has not yet been merged.

## Why VYPRORA?

AI agents can take actions that affect databases and other systems. A reviewer may see a tool call or a short explanation without having a clear view of the consequences.

VYPRORA investigates a narrow question:

**Can a deterministic, task-scoped summary of an agent action's observed database effects help a human reviewer distinguish policy-conforming actions from policy-violating ones?**

This is a research hypothesis, not a proven result.

## Current prototype

The development branch contains a local SQLite effects simulator and a browser-based Effects Observatory. Its current scope includes:

- Running one supported SQL write statement against a disposable copy of a trusted synthetic SQLite fixture.
- Comparing database state before and after execution.
- Recording supported table-read and write activity, including trigger activity.
- Checking observed effects against explicit read/write table policies and row-change limits.
- Demonstrating matched contexts where identical SQL can produce different effects because the fixture triggers differ.
- A loopback-only local browser interface, CLI, regression tests and cross-platform CI.

The prototype deliberately rejects unsupported SQL forms, including standalone reads, SELECT-bearing statements, subqueries, CTEs and REPLACE. It is not a general SQL sandbox, production authorization product, DLP system or universal safety guarantee.

See the [full development README](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/README.md) and [PR #5](https://github.com/gopala95970-bot/vyprora/pull/5) for implementation details and verification status.

## Project phases

We are organizing VYPRORA into **six phases**:

| Phase | Focus | Status |
|---|---|---|
| 1 | Research foundation — define the problem, scope, hypothesis, threat model and prior art | Complete |
| 2 | Effects engine — build the deterministic SQLite fixture simulator, policy checks and effect reports | Complete in development branch |
| 3 | Reliability and hardening — regression tests, SQLite runtime controls, resource limits and fail-closed behavior | Complete in development branch; independent review ongoing |
| 4 | Local Effects Observatory — browser interface, local API, CLI and matched-context comparison | MVP implemented in development branch |
| 5 | Reproducibility and evaluation tooling — packaging, cross-platform CI, scenarios, metrics and experiment materials | Initial tooling implemented; further validation remains |
| 6 | Human-subject study and public release — ethics review where required, preregistration, participant testing, analysis and release | Not started |

Phase completion refers to engineering deliverables, not proof that the research hypothesis is true. The human-subject study has not been conducted and no participant data has been collected.

## Where to start

- [Repository](https://github.com/gopala95970-bot/vyprora)
- [Development branch](https://github.com/gopala95970-bot/vyprora/tree/fix/oracle-scope-sqlite-hardening)
- [PR #5 — implementation and review](https://github.com/gopala95970-bot/vyprora/pull/5)
- [Research protocol v0.1](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/docs/research/protocol-v0.1.md)
- [Related-work review](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/docs/research/related-work.md)
- [Security policy](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/SECURITY.md)

## Research and safety boundaries

VYPRORA is a controlled research prototype. It must only be used with trusted synthetic fixtures and non-production data. Its current SQLite model does not cover network, filesystem, external-service, cross-database or general operating-system effects. An `ALLOW` result means only that the observed effects of a supported statement satisfied the declared synthetic policy.

Do not use this prototype to authorize actions against production or personal databases.

## Contributing

Contributions, careful code review, reproducible bug reports and research feedback are welcome. Please read [CONTRIBUTING.md](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/CONTRIBUTING.md) and [SECURITY.md](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/SECURITY.md) on the development branch before contributing.

---

VYPRORA is an independent research project. Its goal is to make the consequences of AI-agent actions easier to inspect, reason about and evaluate.
