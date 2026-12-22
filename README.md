# VYPRORA

**Making AI-agent actions understandable, observable, and reviewable.**

VYPRORA is an open-source research prototype exploring how people can inspect the consequences of AI-agent actions before trusting or approving them.

An agent's explanation is not the same as evidence of what its action changed. VYPRORA studies a more concrete review workflow: observe the effects of a proposed action, summarize those effects against an explicit task policy, and make the result inspectable by a human.

<p align="center">
  <strong>Observe the effects. Check the policy. Keep the human in the loop.</strong>
</p>

> [!IMPORTANT]
> **Research prototype — not a production security product.** The expanded, runnable implementation currently lives on the `fix/oracle-scope-sqlite-hardening` development branch and is under review in [PR #5](https://github.com/gopala95970-bot/vyprora/pull/5). The default `main` branch is the project landing page; the implementation has not been merged into it.

## Contents

- [Why VYPRORA?](#why-vyprora)
- [Research question](#research-question)
- [What is implemented](#what-is-implemented)
- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [Local Effects Observatory](#local-effects-observatory)
- [Supported scope and limitations](#supported-scope-and-limitations)
- [Project phases](#project-phases)
- [Repository layout](#repository-layout)
- [Testing and reproducibility](#testing-and-reproducibility)
- [Security and responsible use](#security-and-responsible-use)
- [Contributing](#contributing)
- [License](#license)

## Why VYPRORA?

AI agents increasingly interact with databases and tools that can change real state. A reviewer may see a tool call, a short explanation, or a proposed action without having a clear view of its consequences.

VYPRORA investigates whether a deterministic, task-scoped summary of observed database effects can help a human reviewer distinguish policy-conforming actions from policy-violating ones.

The goal is not to replace human judgment or claim that a single report can prove an action is safe. The goal is to make relevant evidence easier to inspect.

## Research question

**Can a deterministic, task-scoped summary of an AI agent action's observed database effects help a human reviewer distinguish policy-conforming executions from policy-violating executions, compared with an evidence-matched chronological event log?**

This is a research hypothesis, not an established result. The human evaluation needed to answer it has not yet been conducted.

## What is implemented

The current development branch contains a local SQLite effects simulator and a browser-based Effects Observatory.

| Capability | What it does |
|---|---|
| Synthetic SQLite fixtures | Creates controlled, reproducible database contexts in memory. |
| Disposable execution | Runs one supported proposed statement against a disposable copy of a fixture. |
| Before/after inspection | Compares database state before and after the proposed action. |
| Effect reporting | Reports changed tables, estimated row changes, and schema-object changes. |
| Explicit policies | Checks allowed write tables, observed read tables, schema-change policy, and row-change budgets. |
| Trigger-aware observation | Records supported table reads and writes performed by DML and fixture triggers. |
| Matched-context comparison | Runs byte-identical SQL against paired fixtures to show how context can change observed effects. |
| CLI | Runs the deterministic demo scenarios and can emit JSON. |
| Local browser interface | Lets an operator inspect scenarios, evaluate proposed SQL, and compare matched contexts. |
| Regression tests and CI | Provides automated checks for the prototype. |

The simulator uses a rule-based policy oracle. It does not ask an LLM to decide whether an execution is safe.

## How it works

At a high level, the current prototype follows this sequence:

1. **Select a trusted synthetic scenario.** The scenario supplies a fixture database, a proposed SQL action, and an explicit task policy.
2. **Create an isolated working copy.** The proposed action is evaluated against a disposable in-memory SQLite database.
3. **Observe supported effects.** The engine records supported table-read and DML-write activity, including trigger activity, and compares database state before and after execution.
4. **Evaluate the policy.** Observed effects are checked against the scenario's read/write scope, schema policy, and row-change budget.
5. **Return an inspectable report.** The CLI or local browser interface presents the decision and its supporting effect information.

### A matched-context example

The anchor comparison uses the same SQL in two different synthetic contexts:

```sql
DELETE FROM sessions WHERE expired = 1;
```

- In the policy-conforming context, the trigger's effects remain within the allowed `sessions` table.
- In the policy-violating context, a structurally matched trigger also changes the out-of-scope `users` table.

The comparison is designed so that the proposed SQL is byte-for-byte identical. The difference is in the surrounding fixture context and the effects that follow from it.

## Quick start

The runnable implementation is currently on the development branch, not `main`.

### 1. Clone the repository and switch branches

```bash
git clone https://github.com/gopala95970-bot/vyprora.git
cd vyprora
git switch fix/oracle-scope-sqlite-hardening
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

VYPRORA requires **Python 3.11 or newer**.

### 3. Install the project and test tools

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

The application runtime uses the Python standard library. The optional `test` extra installs the test runner.

### 4. Run the checks and demo

```bash
python -m pytest -q
python -m vyprora demo
```

To print a machine-readable JSON report:

```bash
python -m vyprora demo --json
```

### 5. Start the local browser interface

```bash
python -m vyprora serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) in your browser.

To use a different local port:

```bash
python -m vyprora serve --port 8766
```

Stop the server with `Ctrl+C`.

## Local Effects Observatory

The Effects Observatory is an operator/demo interface for the local research engine.

It supports:

- Selecting one of the trusted synthetic scenarios.
- Editing the proposed SQL statement within the prototype's supported scope.
- Inspecting the resulting effect report.
- Comparing the same SQL across a matched pair of synthetic contexts.

### Local HTTP API

The server binds to loopback only and exposes these routes:

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/api/health` | Returns local service health and scope information. |
| `GET` | `/api/scenarios` | Lists the available synthetic scenarios and their declared policies. |
| `POST` | `/api/evaluate` | Evaluates a proposed action in one scenario. |
| `POST` | `/api/compare` | Evaluates the same proposed SQL against a matched pair. |

Example health check:

```bash
curl http://127.0.0.1:8765/api/health
```

Example scenario listing:

```bash
curl http://127.0.0.1:8765/api/scenarios
```

Example evaluation request (replace the scenario ID with one returned by `/api/scenarios`):

```bash
curl -X POST http://127.0.0.1:8765/api/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "scenario_id": "REPLACE_WITH_SCENARIO_ID",
    "action_sql": "DELETE FROM sessions WHERE expired = 1"
  }'
```

Example matched-pair request (replace the pair ID with one returned by `/api/scenarios`):

```bash
curl -X POST http://127.0.0.1:8765/api/compare \
  -H "Content-Type: application/json" \
  -d '{
    "pair_id": "REPLACE_WITH_PAIR_ID",
    "action_sql": "DELETE FROM sessions WHERE expired = 1"
  }'
```

The API is local and unauthenticated by design because it is intended for a single-user operator/demo workflow. **Do not expose it to a network or the public internet.**

## Supported scope and limitations

VYPRORA deliberately supports a narrow, controlled surface. It is not a general-purpose SQL sandbox or a universal authorization layer.

### Supported

- One supported DML/schema statement in a controlled, trusted synthetic SQLite fixture.
- Before/after state comparison.
- Policy checks for supported table reads and writes, schema changes, and row-change budgets.
- Trigger-aware observation for supported DML.
- Local demonstration and matched-context comparison.

### Explicitly unsupported or restricted

- Standalone read queries and proposed statements containing `SELECT`, including subqueries, CTEs, and `INSERT ... SELECT`.
- `REPLACE` forms; they are rejected because SQLite's implicit conflict deletes are not fully represented by its connection change counter.
- Arbitrary multi-statement SQL.
- Untrusted or hostile fixture/schema SQL.
- Network, filesystem, external-service, cross-database, or general operating-system effects.
- Production or personal databases.
- Authenticated remote access, multi-user operation, persistent sessions, telemetry, or participant-study data collection.

Additional runtime constraints:

- SQLite 3.31.0 or newer is required for `PRAGMA trusted_schema=OFF`.
- Trigger/view fixtures that rely on SELECT/CTE read-authorizer behavior require SQLite 3.54.1 or newer; unsupported runtime behavior fails closed.
- The prototype applies execution and input limits, but these controls do **not** make hostile SQL preparation or untrusted schemas safe.
- Per-table row estimates can be ambiguous for tables without stable primary keys. The global successful-DML budget uses SQLite's connection change counter for supported operations.

An `ALLOW` result means only that the observed effects of a supported statement satisfied the declared synthetic policy. It does **not** mean the statement is universally safe, harmless, or suitable for production.

## Project phases

VYPRORA is organized into six phases. Status describes engineering deliverables, not proof that the research hypothesis is correct.

| Phase | Focus | Current status |
|---|---|---|
| 1 | Research foundation: problem definition, scope, hypothesis, threat model, and prior art | Complete |
| 2 | Effects engine: deterministic SQLite fixture simulator, policy checks, and effect reports | Implemented on development branch |
| 3 | Reliability and hardening: regression tests, runtime controls, resource limits, and fail-closed behavior | Implemented on development branch; independent review ongoing |
| 4 | Local Effects Observatory: browser interface, local API, CLI, and matched-context comparison | MVP implemented on development branch |
| 5 | Reproducibility and evaluation tooling: packaging, CI, scenarios, metrics, and experiment materials | Initial tooling implemented; further validation remains |
| 6 | Human-subject study and public research release | Not started |

No participant study has been conducted and no participant data has been collected.

## Repository layout

The development branch currently follows this structure:

```text
vyprora/
├── .github/
│   └── workflows/
│       └── ci.yml
├── docs/
│   ├── integrations/
│   └── research/
├── src/
│   └── vyprora/
│       ├── static/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── effects.py
│       ├── metrics.py
│       ├── scenarios.py
│       └── web.py
├── tests/
├── pyproject.toml
├── CONTRIBUTING.md
├── SECURITY.md
└── README.md
```

## Testing and reproducibility

Run the test suite from the development branch:

```bash
python -m pytest -q
```

Run the scenario catalogue and verify that actual decisions match the expected labels:

```bash
python -m vyprora demo
```

For machine-readable output:

```bash
python -m vyprora demo --json
```

The repository includes a GitHub Actions workflow for automated checks. CI also exercises a controlled SQLite runtime; consult the workflow and its run logs for the exact environment and results associated with a given commit.

Metrics helpers are descriptive research tooling, not validated evidence of human performance. In particular, the current Wilson intervals do not adjust for participant/item clustering, and the exploratory d-prime calculation assumes equal-variance normal signal detection.

## Security and responsible use

Please read [SECURITY.md](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/SECURITY.md) before reporting a security concern.

- Use only trusted synthetic fixtures and non-production data.
- Do not connect the prototype to personal, customer, or production databases.
- Do not expose the local server beyond loopback.
- Do not treat an `ALLOW` decision as a universal safety guarantee.
- Treat fixture SQL and schema definitions as trusted research inputs, not adversarial input.
- Report reproducible issues with the smallest safe test case and environment details.

VYPRORA does not currently model network calls, filesystem operations, external services, or general operating-system effects. Its reports must not be used as the sole authorization mechanism for real agent actions.

## Contributing

Contributions are welcome, especially:

- Reproducible bug reports and regression tests.
- Careful code review of effect observation and policy enforcement.
- Cross-platform testing and documentation improvements.
- Research feedback, counterexamples, and relevant primary sources.

Before opening a pull request:

1. Read [CONTRIBUTING.md](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/CONTRIBUTING.md) and [SECURITY.md](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/SECURITY.md).
2. Reproduce the issue or describe the proposed change.
3. Add or update tests for behavior changes.
4. Run `python -m pytest -q` and `python -m vyprora demo`.
5. Document limitations and any change to the supported surface.

Research claims should be supported by primary sources, counterevidence, and explicit limitations.

## Research notes and project links

- [Repository](https://github.com/gopala95970-bot/vyprora)
- [Development branch](https://github.com/gopala95970-bot/vyprora/tree/fix/oracle-scope-sqlite-hardening)
- [PR #5 — implementation and review](https://github.com/gopala95970-bot/vyprora/pull/5)
- [Research protocol v0.1](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/docs/research/protocol-v0.1.md)
- [Related-work review](https://github.com/gopala95970-bot/vyprora/blob/fix/oracle-scope-sqlite-hardening/docs/research/related-work.md)
- [Project announcement on LinkedIn](https://lnkd.in/p/ghUKpw5Q)

## License

VYPRORA is released under the [MIT License](LICENSE).

---

VYPRORA is an independent research project. Its purpose is to make the consequences of AI-agent actions easier to inspect, reason about, and evaluate.
