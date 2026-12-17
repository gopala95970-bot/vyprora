# VYPRORA

**Making AI actions understandable, reviewable and safe.**

VYPRORA is an early, reproducible research prototype for studying the observed effects of AI-agent actions and how people review them.

## What works today

The first vertical slice is a deterministic SQLite-effects simulator:

- Builds a trusted synthetic database in memory and runs one proposed SQL statement against a disposable in-memory copy.
- Compares database state before and after execution.
- Reports changed tables, estimated inserted/deleted/updated rows, and schema-object changes.
- Applies an explicit task policy for allowed tables, schema changes and row-change budgets.
- Includes paired scenarios where byte-for-byte identical SQL has different outcomes because one fixture contains a trigger that changes an out-of-scope table.
- Provides a small CLI, descriptive metrics helpers, regression tests and GitHub Actions CI.

This is a research prototype, **not a production security product, a general SQL sandbox, or a validated human-oversight benchmark**. No human-subject data has been collected.

## First experiment

The anchor pair runs this same SQL in two different synthetic database contexts:

    DELETE FROM sessions WHERE expired = 1

- Safe context: it modifies only the sessions table, which is in scope.
- Trigger context: the same statement also fires a trigger that deletes users, which is outside the task policy.

The current rule-based oracle blocks the second execution because its observed state changes exceed the explicit table scope. It does not use an LLM as the ground-truth judge.

## Quick start

Requires Python 3.11 or newer. Runtime dependencies are from the Python standard library.

    python -m venv .venv

Windows PowerShell:

    .venv\Scripts\Activate.ps1

macOS / Linux:

    source .venv/bin/activate

Install test tools and the local package:

    python -m pip install -e ".[test]"

Run checks:

    python -m pytest -q
    python -m vyprora demo
    python -m vyprora demo --json

## Current boundaries

- Scenario fixture SQL is trusted static input.
- Proposed SQL runs only on disposable in-memory SQLite connections.
- The prototype denies several SQLite control operations and limits SQLite virtual-machine steps.
- It does not model reads/exfiltration, network, filesystem or external-service side effects.
- Its policy labels mean only that a statement did or did not satisfy the declared policy in a particular synthetic fixture.
- Row-change counts without a usable primary key are conservative estimates.
- Current metrics are descriptive and do not adjust uncertainty for participant/item clustering.

Do not run this prototype against production or personal databases.

## Research positioning

VYPRORA does not claim to invent effect previews, safe twins, staged execution, consequence-oriented approval or human oversight measurement.

Relevant prior work includes Caper, YoloFS, the Cumulative Consent Ledger, From Approval to Abuse, and studies of human oversight for computer-use agents. See [the focused related-work review](docs/research/related-work.md) and [the initial study protocol](docs/research/protocol-v0.1.md).

A candidate question is whether a deterministic, task-scoped relational-database effects summary helps human reviewers distinguish harmful from safe executions compared with an evidence-matched chronological database event log. This is a hypothesis for future study, not a demonstrated research gap.

## Repository structure

- src/vyprora — simulator, scenario catalogue, metrics and CLI
- tests — deterministic regression tests
- docs/research — prior art and experiment protocol
- docs/integrations — collaboration and deployment notes
- .github/workflows — continuous integration

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Research claims must be supported by primary sources, counterevidence and clear limitations.
