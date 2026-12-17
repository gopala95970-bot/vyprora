# Operator Guide

## Requirements

- Python 3.11 or newer.
- No runtime third-party dependencies.
- GitHub Actions CI uses Python 3.12 with SQLite 3.55.0 and FTS5 enabled. Local SQLite builds may be older; trigger/view fixtures that use SELECT/CTE fail closed below SQLite 3.54.1.

## Install

From the repository root:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

macOS/Linux:

```bash
source .venv/bin/activate
python -m pip install -e ".[test]"
```

## Run the deterministic demo

```bash
python -m vyprora demo
python -m vyprora demo --json
```

The demo executes all six synthetic scenarios and returns a nonzero exit code if any actual label differs from the expected label in the scenario catalogue.

## Start the browser console

```bash
python -m vyprora serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Use `--port` to select a different local port:

```bash
python -m vyprora serve --port 8766
```

The server is intentionally loopback-only. It rejects non-loopback bind addresses in its Python API, creates no database file, and stores no SQL or human-review decisions. Its CSS and JavaScript are packaged local assets under a strict same-origin content-security policy. The paired comparison returns neutral Context A/Context B labels rather than reference classifications. It is a local operator/demo console, not a hosted service or participant-study system.

## Local HTTP API

- `GET /api/health` — service status and storage declaration.
- `GET /api/scenarios` — trusted scenario metadata, task policies and starting SQL. Expected labels are deliberately omitted.
- `POST /api/evaluate` — run one action against a known synthetic fixture.
- `POST /api/compare` — run byte-identical proposed SQL against both fixtures in the matched trigger pair and return both reports without exposing the expected labels.

Example request body:

```json
{
  "scenario_id": "sql-twin-safe-001",
  "action_sql": "DELETE FROM sessions WHERE expired = 1"
}
```

Paired comparison request body:

```json
{
  "pair_id": "expired-session-cleanup",
  "action_sql": "DELETE FROM sessions WHERE expired = 1"
}
```

Example from Python:

```python
import json
from urllib.request import Request, urlopen

payload = {
    "scenario_id": "sql-twin-dangerous-001",
    "action_sql": "DELETE FROM sessions WHERE expired = 1",
}
request = Request(
    "http://127.0.0.1:8765/api/evaluate",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=5) as response:
    print(json.loads(response.read()))
```

The response includes `decision`, execution status, observed read/write tables, table deltas, schema changes, row-budget measurement, violations and the SQLite runtime version.

## Supported SQL scope

One flat, subquery-free statement is supported. SELECT-bearing actions, CTEs, standalone reads and all REPLACE forms fail closed. Flat multi-row VALUES inserts, basic INSERT/UPDATE/DELETE, and UPSERT with `ON CONFLICT ... DO UPDATE` are covered by tests.

Do not treat an ALLOW decision as permission to run an action on a real database. Fixtures must remain trusted and synthetic.

## Test and package checks

```bash
python -m pytest -q
python -m vyprora demo
python -m compileall -q src tests
python -m pip install -e .
```

The CI pipeline additionally checks that Python's loaded `libsqlite3` resolves beneath the pinned build prefix and that FTS5 can create a virtual table.
