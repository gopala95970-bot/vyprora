<p align="center"><img src="assets/vyprora-banner.svg" alt="VYPRORA — Understand, observe, review" width="100%"/></p>

<p align="center">
  <strong>Making AI-agent database effects understandable, observable, and reviewable.</strong><br/>
  A research-driven project for evidence-based human oversight.
</p>

<p align="center">
  <a href="https://github.com/gopala95970-bot/vyprora/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/gopala95970-bot/vyprora/actions/workflows/ci.yml/badge.svg?branch=main"/></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white"/>
  <img alt="MIT License" src="https://img.shields.io/github/license/gopala95970-bot/vyprora"/>
  <img alt="Version 0.2.0" src="https://img.shields.io/badge/version-0.2.0-7856E8"/>
  <img alt="Research prototype" src="https://img.shields.io/badge/status-research%20prototype-0891B2"/>
</p>

> [!IMPORTANT]
> **Research prototype — not a production security product.** VYPRORA currently provides a constrained SQLite write-effects simulator, synthetic matched-context scenarios, a loopback-only browser observatory, a CLI, and reproducible tests. It is not a hostile-SQL sandbox, general SQL firewall, production authorization layer, or validated human-oversight benchmark.

## What is VYPRORA?

An AI agent's explanation of an action is not the same as evidence of what the action changed. Database triggers, constraints, and schema context can produce effects that are not obvious from the proposed statement alone.

VYPRORA investigates whether a deterministic, task-scoped summary of observed database effects can help a human reviewer distinguish policy-conforming executions from policy-violating ones.

**The core idea:** inspect the effects, evaluate them against an explicit task policy, and give the reviewer evidence—not an automated claim that an action is universally safe.

## System model

<p align="center"><img src="assets/vyprora-architecture.svg" alt="VYPRORA system architecture: proposed action, disposable SQLite fixture, effects observer, deterministic policy evaluator, and human review" width="100%"/></p>

The current evaluator is **deterministic and rule-based**. VYPRORA does not require a trained machine-learning model or ask an LLM to make the `ALLOW` decision.

1. **Proposed action:** accept one statement from the supported SQL surface.
2. **Disposable SQLite fixture:** execute against an isolated in-memory copy of a trusted synthetic database.
3. **Effects observer:** capture supported table reads and writes and compare before/after state.
4. **Policy evaluator:** check the observed effects against the declared task policy.
5. **Human review:** inspect the report, policy decision, and limitations before making a real-world decision.

## At a glance

| Area | Current state |
|---|---|
| Research foundation | Initial foundation complete |
| SQLite effects engine | Implemented |
| Reliability and hardening | Implemented; independent review ongoing |
| Local Effects Observatory | MVP implemented |
| Evaluation and reproducibility | Initial scenarios, metrics, tests, and CI implemented |
| Human validation and public research release | Not started |
| Release line | 0.2.0 |
| Runtime dependencies | Python standard library |
| License | MIT |

## Explore the project

- **Run VYPRORA:** [Quick start](#quick-start)
- **Understand the phases:** [Phase-by-phase roadmap](#phase-by-phase-roadmap)
- **Inspect the browser tool:** [Local Effects Observatory](#local-effects-observatory)
- **Understand the research:** [Research question](#research-question) · [Protocol v0.1](docs/research/protocol-v0.1.md) · [Related work](docs/research/related-work.md)
- **Contribute:** [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)

## Research question

**Can a deterministic, task-scoped summary of an AI-agent action's observed database effects help a human reviewer distinguish policy-conforming executions from policy-violating executions, compared with an evidence-matched chronological event log?**

This is a research hypothesis, not an established result. The human evaluation needed to answer it has not been conducted. No participant data has been collected.

## Current capabilities

| Capability | What it does |
|---|---|
| Synthetic SQLite fixtures | Creates controlled, reproducible database contexts in memory |
| Disposable execution | Runs one supported proposed statement against a disposable fixture copy |
| Before/after inspection | Compares database state before and after execution |
| Effect reports | Reports changed tables, estimated row changes, schema changes, execution status, and policy violations |
| Explicit task policies | Checks write scope, observed read scope, schema-change policy, and row-change budgets |
| Trigger-aware observation | Observes supported table reads and writes performed by DML and fixture triggers |
| Matched-context comparison | Runs byte-identical SQL against paired contexts and compares their observed effects |
| CLI | Runs deterministic scenarios and emits human-readable or JSON output |
| Local Effects Observatory | Browser interface for scenario inspection, evaluation, and paired comparison |
| Automated verification | Regression tests and GitHub Actions CI for supported environments |

## Quick start

### Requirements

- Python 3.11 or newer.
- Git.
- SQLite 3.31.0+ for `PRAGMA trusted_schema=OFF`.
- SQLite 3.54.1+ for trigger/view fixtures relying on SELECT/CTE read-authorizer behavior.

### 1. Clone the repository

```bash
git clone https://github.com/gopala95970-bot/vyprora.git
cd vyprora
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install and verify

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m pytest -q
python -m vyprora demo
```

For JSON output:

```bash
python -m vyprora demo --json
```

### 4. Launch the Observatory

```bash
python -m vyprora serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). To use another port, run `python -m vyprora serve --port 8766`. Stop the server with `Ctrl+C`.

## Local Effects Observatory

The repository includes a browser-based local interface for selecting a synthetic scenario, inspecting its declared policy, editing a proposed statement within the supported surface, previewing observed effects, and comparing matched contexts.

The UI is served by the local Python application from `src/vyprora/static/`. It is not a hosted service.

<p align="center"><img src="assets/vyprora-observatory-map.svg" alt="Illustrative interface map of the VYPRORA local Effects Observatory, showing a trigger side-effect scenario and its BLOCK report" width="100%"/></p>

<sub>The interface image is an illustrative map based on the current UI structure, not a captured runtime screenshot. Launch the app to see the live console.</sub>

| API | Purpose |
|---|---|
| `GET /api/health` | Local service health and scope information |
| `GET /api/scenarios` | Available synthetic scenarios and declared policies |
| `POST /api/evaluate` | Evaluate a proposed action in one scenario |
| `POST /api/compare` | Evaluate identical proposed SQL across a matched pair |

Quick API check:

```bash
curl http://127.0.0.1:8765/api/health
curl http://127.0.0.1:8765/api/scenarios
```

The service binds to loopback only. It is local and unauthenticated by design. **Do not expose it to a LAN, public host, or the internet.** No database, SQL, credentials, telemetry, or participant decisions are persisted or collected.

## Matched-context experiment

The anchor experiment runs identical SQL in two synthetic contexts. The trigger behavior differs, so the observed effects—and policy result—differ.

<p align="center"><img src="assets/vyprora-matched-context.svg" alt="Matched-context experiment comparing an in-scope trigger with an out-of-scope users-table side effect" width="100%"/></p>

The exact proposed statement is:

```sql
DELETE FROM sessions WHERE expired = 1;
```

- **Policy-conforming context:** the trigger's write attempt stays within the allowed `sessions` table and changes zero additional rows in this fixture.
- **Policy-violating context:** a structurally matched trigger also deletes from the out-of-scope `users` table.

The proposed SQL is byte-for-byte identical. The surrounding fixture context changes the resulting effects. The deterministic oracle evaluates those effects against the declared task policy.

## Phase-by-phase roadmap

VYPRORA is developed through six independently documented phases.

<p align="center"><img src="assets/vyprora-roadmap.svg" alt="Six-phase VYPRORA roadmap, with Phase 03 reliability and security review highlighted as the active focus" width="100%"/></p> A phase is not marked complete merely because a document exists: status must reflect implementation or research evidence and verification.

| Phase | Focus | Status | Workspace |
|---|---|---|---|
| **01** | Research foundation and problem framing | ✅ Initial foundation complete | [Open Phase 01](docs/phases/01-research-foundation.md) |
| **02** | Deterministic SQLite effects engine | ✅ Implemented | [Open Phase 02](docs/phases/02-effects-engine.md) |
| **03** | Reliability, security boundaries, independent review | 🟣 Review ongoing | [Open Phase 03](docs/phases/03-reliability-security.md) |
| **04** | Local Effects Observatory and operator workflow | ✅ MVP implemented | [Open Phase 04](docs/phases/04-effects-observatory.md) |
| **05** | Evaluation, metrics, reproducibility, and CI | 🟡 Initial tooling implemented | [Open Phase 05](docs/phases/05-evaluation-reproducibility.md) |
| **06** | Human validation, findings, and research release | ⚪ Not started | [Open Phase 06](docs/phases/06-validation-release.md) |

**Active focus:** Phase 03 review and remediation tracking, followed by Phase 05 validation improvements. Phase 06 must not begin participant recruitment or data collection until an appropriate study protocol, ethics/consent requirements, and review process are established.

See the [phase execution index](docs/phases/README.md) for the current work queue, dependency rules, decision log, and analysis template.

## Supported scope and limitations

VYPRORA intentionally supports a narrow, controlled surface.

<p align="center"><img src="assets/vyprora-phase03-boundary.svg" alt="VYPRORA supported research trust boundary and excluded external effects" width="100%"/></p>

### Supported

- One supported DML/schema statement in a controlled, trusted synthetic SQLite fixture.
- Disposable in-memory execution and before/after state comparison.
- Policy checks for supported table reads and writes, schema changes, and row-change budgets.
- Trigger-aware observation for supported DML.
- Local scenario evaluation and matched-context comparison.

### Unsupported or restricted

- Standalone read queries and proposed statements containing `SELECT`, including subqueries, CTEs, and `INSERT ... SELECT`.
- All `REPLACE` forms; they are rejected because SQLite's implicit conflict deletes are not fully represented by its connection change counter.
- Arbitrary multi-statement SQL.
- Untrusted or hostile fixture/schema SQL.
- Network, filesystem, external-service, cross-database, or general operating-system effects.
- Production or personal databases.
- Authenticated remote access, multi-user operation, persistent sessions, telemetry, or participant-study data collection.

The prototype applies SQL/input and execution limits, but those controls do **not** make hostile SQL preparation or untrusted schemas safe. Per-table row estimates can be ambiguous for tables without stable primary keys.

An `ALLOW` result means only that the supported observed effects conformed to the declared synthetic policy. It is not a universal safety guarantee and must never be used as the sole authorization mechanism for real agent actions.

## Repository structure

```text
vyprora/
├── .github/workflows/       # CI
├── assets/                  # README banner, architecture, experiment, UI and roadmap visuals
├── docs/
│   ├── phases/              # Six phase workspaces and execution index
│   ├── research/            # Protocol, related work, review records
│   ├── integrations/        # Integration notes
│   ├── architecture.md
│   ├── operator-guide.md
│   └── roadmap.md
├── src/vyprora/
│   ├── static/              # Packaged browser UI
│   ├── effects.py           # Effects engine and policy evaluation
│   ├── scenarios.py         # Trusted synthetic scenarios
│   ├── metrics.py           # Descriptive evaluation metrics
│   ├── cli.py               # CLI
│   └── web.py               # Loopback-only local API and UI server
├── tests/
├── CHANGELOG.md
├── CITATION.cff
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
└── README.md
```

## Testing and reproducibility

Run the checks locally:

```bash
python -m pytest -q
python -m vyprora demo
python -m vyprora demo --json
```

The GitHub Actions workflow covers Ubuntu and Windows. The Ubuntu job builds and verifies a pinned SQLite runtime with FTS5, runs tests and demos, and checks that the browser assets are included in the built wheel. The Windows job runs portable regression tests, the deterministic demo, and source compilation. Use the [CI workflow](https://github.com/gopala95970-bot/vyprora/actions/workflows/ci.yml) for the authoritative result for the current commit.

Metrics are descriptive research tooling, not validated evidence of human performance. Current Wilson intervals do not adjust for participant/item clustering; the exploratory d-prime calculation assumes equal-variance normal signal detection.

## Security and responsible use

Read [SECURITY.md](SECURITY.md) before reporting a security concern.

- Use only trusted synthetic fixtures and non-production data.
- Do not connect VYPRORA to personal, customer, or production databases.
- Do not expose the local server beyond loopback.
- Do not treat an `ALLOW` decision as a universal safety guarantee.
- Treat fixture SQL and schema definitions as trusted research inputs.
- Report reproducible issues with a minimal test case and environment details.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). Useful contributions include reproducible bug reports, regression tests, careful review of effect observation and policy enforcement, cross-platform verification, and research feedback supported by primary sources and counterevidence.

Before opening a pull request, run `python -m pytest -q` and `python -m vyprora demo`, document behavior changes and limitations, and include tests for changed behavior.

## Example report outputs

An evaluation returns structured evidence rather than only a yes/no label. The report can include execution status, changed tables, observed reads and writes, table-level row estimates, schema changes, measurement method, policy violations, SQLite runtime version, and an error description when execution fails.

| Matched context | Observed writes | Policy result |
|---|---|---|
| Safe trigger context | `sessions` | `ALLOW` |
| Out-of-scope trigger context | `sessions`, `users` | `BLOCK` |

These are synthetic demonstrations. `ALLOW` is limited to conformance with the declared fixture policy and is not a production authorization decision.

## Research and project links

- [Architecture](docs/architecture.md)
- [Operator guide](docs/operator-guide.md)
- [Roadmap](docs/roadmap.md)
- [Phase execution index](docs/phases/README.md)
- [Related-work review](docs/research/related-work.md)
- [Phase 03 Engineering Review 001 — HTTP input validation](docs/research/phase-03-review-001.md)
- [Research protocol v0.1](docs/research/protocol-v0.1.md)
- [Changelog](CHANGELOG.md)
- [GitHub repository](https://github.com/gopala95970-bot/vyprora)
- [Project announcement](https://lnkd.in/p/ghUKpw5Q)

## License

Released under the [MIT License](LICENSE).

---

<p align="center">
  <strong>Observe the effects. Check the policy. Keep the human in the loop.</strong><br/>
  <sub>VYPRORA is an independent research project. Claims remain bounded by the implementation, evidence, and documented limitations.</sub>
</p>
