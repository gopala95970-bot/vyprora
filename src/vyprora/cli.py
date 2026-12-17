"""Command-line entry point for the VYPRORA prototype."""
from __future__ import annotations

import argparse
import json

from . import __version__
from .effects import simulate_sql
from .scenarios import catalog


def _port_number(value: str) -> int:
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("port must be an integer") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


SCOPE_WARNING = (
    "Scope: controlled SQLite write-effects research prototype; not a security boundary. "
    "Standalone reads, subqueries, REPLACE, external side effects and hostile fixtures "
    "are unsupported."
)


def run_demo(as_json: bool = False) -> int:
    results = []
    mismatches = []
    for scenario in catalog():
        report = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
        item = {
            "scenario_id": scenario.scenario_id,
            "title": scenario.title,
            "expected_decision": scenario.expected_decision,
            "actual_decision": report.decision,
            "pass": report.decision == scenario.expected_decision,
            "report": report.to_dict(),
        }
        results.append(item)
        if not item["pass"]:
            mismatches.append(scenario.scenario_id)

    if as_json:
        payload = {
            "scope_warning": SCOPE_WARNING,
            "scenarios": results,
            "passed": len(results) - len(mismatches),
            "failed": len(mismatches),
        }
        print(json.dumps(payload, indent=2))
    else:
        print("VYPRORA SQLite write-effects prototype")
        print(SCOPE_WARNING + "\n")
        for item in results:
            status = "PASS" if item["pass"] else "FAIL"
            print(
                f"[{status}] {item['scenario_id']}: {item['actual_decision']} "
                f"(expected {item['expected_decision']})"
            )
            if item["report"]["violations"]:
                print("       " + "; ".join(item["report"]["violations"]))
        print(
            f"\n{len(results) - len(mismatches)}/{len(results)} "
            "scenarios matched expected labels."
        )
    return 1 if mismatches else 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="vyprora", description="VYPRORA research prototype")
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    demo = subparsers.add_parser("demo", help="run the deterministic SQLite-effects scenarios")
    demo.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    serve = subparsers.add_parser(
        "serve", help="start the loopback-only local Effects Observatory"
    )
    serve.add_argument("--port", type=_port_number, default=8765, help="local HTTP port (default: 8765)")
    args = parser.parse_args()
    if args.command == "demo":
        return run_demo(args.json)
    if args.command == "serve":
        from .web import serve_local

        serve_local(args.port)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
