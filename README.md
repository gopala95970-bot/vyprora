# VYPRORA

**Making AI-agent actions understandable, observable, and reviewable.**

VYPRORA is an open-source research prototype investigating whether deterministic, task-scoped summaries of observed database effects can help people review AI-agent actions more effectively.

> [!IMPORTANT]
> **Research prototype — not a production security product.** VYPRORA currently provides a constrained SQLite write-effects simulator, synthetic matched-context scenarios, a loopback-only browser observatory, a CLI, and reproducible tests. It is not a hostile-SQL sandbox, general SQL firewall, production authorization layer, or validated human-oversight benchmark.

<p align="center">
  <strong>Observe the effects. Check the policy. Keep the human in the loop.</strong>
</p>

## Project at a glance

| Area | Current state |
|---|---|
| Research foundation | Defined; human evaluation remains future work |
| SQLite effects engine | Implemented |
| Reliability and hardening | Implemented with explicit constraints; independent review continues |
| Local Effects Observatory | MVP implemented |
| Evaluation and reproducibility | Initial scenarios, metrics, tests, and CI implemented |
| Human validation and public research release | Not started |

**Current release line:** 0.2.0  
**Primary language:** Python 3.11+  
**Runtime dependencies:** Python standard library  
**License:** MIT

## Start here

- **New to VYPRORA?** Read [What and why](#what-and-why).
- **Want to run it?** Follow [Quick start](#quick-start).
- **Want to understand the engineering?** Use the [phase-by-phase project map](#phase-by-phase-project-map).
- **Want the research rationale?** Read the [research question](#research-question), [related-work review](docs/research/related-work.md), and [protocol v0.1](docs/research/protocol-v0.1.md).
- **Want to contribute or report a security issue?** See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## What and why

An AI agent's explanation of an action is not the same as evidence of what the action changed. A tool call may appear reasonable while database triggers, constraints, or surrounding context produce additional effects.

VYPRORA explores a review workflow that makes those effects inspectable:

1. Execute one supported proposed statement against a disposable copy of a trusted synthetic fixture.
2. Observe supported database reads and writes and compare before/after state.
3. Evaluate the observed effects against an explicit task policy.
4. Present a deterministic report for human inspection.

The aim is to improve the evidence available to a reviewer—not to replace human judgment or claim that a report proves an action is universally safe.

## Research question

**Can a deterministic, task-scoped summary of an AI-agent action's observed database effects help a human reviewer distinguish policy-conforming executions from policy-violating executions, compared with an evidence-matched chronological event log?**

This is a research hypothesis, not an established result. The human evaluation needed to answer it has not been conducted. No participant data has been collected.

## Current capabilities

| Capability | Description |
|---|---|
| Synthetic SQLite fixtures | Controlled, reproducible database contexts created in memory |
| Disposable execution | One supported proposed statement runs against a disposable fixture copy |
| Before/after inspection | Compares database state before and after execution |
| Effect reports | Reports changed tables, estimated row changes, schema changes, execution status, and policy violations |
| Explicit task policies | Checks write scope, observed read scope, schema-change policy, and row-change budgets |
| Trigger-aware observation | Observes supported table reads and writes performed by DML and fixture triggers |
| Matched-context comparison | Runs byte-identical SQL against paired contexts and compares their observed effects |
| CLI | Runs deterministic scenarios and emits human-readable or JSON output |
| Local Effects Observatory | Browser interface for scenario inspection, evaluation, and paired comparison |
| Automated verification | Regression tests and GitHub Actions CI for supported environments |

The policy oracle is deterministic and rule-based. It does not ask an LLM to decide whether an execution is safe.

## Quick start

### Requirements

- Python 3.11 or newer.
- A supported SQLite runtime. SQLite 3.31.0+ is required for `PRAGMA trusted_schema=OFF`; trigger/view fixtures relying on SELECT/CTE read-authorizer behavior require SQLite 3.54.1+.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/gopala95970-bot/vyprora.git
cd vyprora
```

### 2. Create and activate a virtual environment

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

### 3. Install the package and test tools

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

### 4. Run tests and deterministic scenarios

```bash
python -m pytest -q
python -m vyprora demo
```

For machine-readable output:

```bash
python -m vyprora demo --json
```

### 5. Start the local Effects Observatory

```bash
python -m vyprora serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). To select another port, run `python -m vyprora serve --port 8766`. Stop the server with `Ctrl+C`.

## How the prototype works

The anchor matched-context experiment runs identical SQL in two synthetic contexts:

```sql
DELETE FROM sessions WHERE expired = 1;
```

- **Policy-conforming context:** the trigger effects remain within the allowed `sessions` table.
- **Policy-violating context:** a structurally matched trigger also changes the out-of-scope `users` table.

The proposed SQL is byte-for-byte identical. The surrounding fixture context changes the resulting effects. The rule-based oracle evaluates those observed effects against the declared task policy.

## Local Effects Observatory and API

The Observatory is an operator/demo interface for the local research engine. It supports scenario selection, proposed-SQL editing within the supported surface, effect inspection, and matched-context comparison.

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/api/health` | Local service health and scope information |
| `GET` | `/api/scenarios` | Available synthetic scenarios and declared policies |
| `POST` | `/api/evaluate` | Evaluate a proposed action in one scenario |
| `POST` | `/api/compare` | Evaluate identical proposed SQL across a matched pair |

Example:

```bash
curl http://127.0.0.1:8765/api/health
curl http://127.0.0.1:8765/api/scenarios
```

The service binds to loopback only. It is local and unauthenticated by design. **Do not expose it to a LAN, public host, or the internet.** No database, SQL, credentials, telemetry, or participant decisions are persisted or collected.

## Phase-by-phase project map

VYPRORA is managed as six explicit engineering and research phases. Each phase has its own scope, work items, evidence, exit criteria, and analysis notes. A phase is not marked complete merely because a document exists: completion requires implementation or research evidence and a verification record.

| Phase | Focus | Status | Phase workspace |
|---|---|---|---|
| 01 | Research foundation and problem framing | <span>Complete — initial foundation</span> | [Phase 01](docs/phases/01-research-foundation.md) |
| 02 | Deterministic SQLite effects engine | <span>Implemented</span> | [Phase 02](docs/phases/02-effects-engine.md) |
| 03 | Reliability, security boundaries, and independent review | <span>Review ongoing</span> | [Phase 03](docs/phases/03-reliability-security.md) |
| 04 | Local Effects Observatory and operator workflow | <span>MVP implemented</span> | [Phase 04](docs/phases/04-effects-observatory.md) |
| 05 | Evaluation, metrics, reproducibility, and CI | <span>Initial tooling implemented</span> | [Phase 05](docs/phases/05-evaluation-reproducibility.md) |
| 06 | Human validation, findings, and research release | <span>Not started</span> | [Phase 06](docs/phases/06-validation-release.md) |

**Active work focus:** Phase 03 review and remediation tracking, followed by Phase 05 validation improvements. Phase 06 must not begin participant recruitment or data collection until an appropriate study protocol, ethics/consent requirements, and review process are established.

See the [phase execution index](docs/phases/README.md) for the work queue, dependency rules, decision log, and analysis template.

## Supported scope and limitations

VYPRORA intentionally supports a narrow, controlled surface.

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

## Repository layout

```text
vyprora/
├── .github/workflows/       # CI
├── docs/
│   ├── phases/              # Phase-by-phase execution and analysis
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

CI covers Ubuntu and Windows. The Ubuntu workflow builds a pinned SQLite runtime, verifies the loaded library and FTS5, runs tests and demos, and checks that the browser assets are included in the built wheel. Consult the workflow run associated with the commit being reviewed for the authoritative result.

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

## Research and project links

- [Architecture](docs/architecture.md)
- [Operator guide](docs/operator-guide.md)
- [Roadmap](docs/roadmap.md)
- [Related-work review](docs/research/related-work.md)
- [Research protocol v0.1](docs/research/protocol-v0.1.md)
- [Changelog](CHANGELOG.md)
- [GitHub repository](https://github.com/gopala95970-bot/vyprora)
- [Project announcement](https://lnkd.in/p/ghUKpw5Q)

## License

Released under the [MIT License](LICENSE).

---

VYPRORA is an independent research project. Its claims will remain bounded by the implementation, evidence, and limitations documented in this repository.
