"""Loopback-only local Effects Observatory for VYPRORA.

The server uses only the Python standard library, stores no participant data,
and refuses non-loopback bind addresses by design.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .effects import simulate_sql
from .scenarios import catalog


MAX_REQUEST_BYTES = 1_100_000
STATIC_DIR = Path(__file__).with_name("static")
STATIC_INDEX = STATIC_DIR / "index.html"
STATIC_ASSETS = {"app.js": "text/javascript; charset=utf-8", "styles.css": "text/css; charset=utf-8"}


def _scenario_payload() -> list[dict[str, Any]]:
    payload = []
    for scenario in catalog():
        payload.append(
            {
                "scenario_id": scenario.scenario_id,
                "title": scenario.title,
                "description": scenario.description,
                "pair_id": scenario.pair_id,
                "variant": scenario.variant,
                "action_sql": scenario.action_sql,
                "policy": {
                    "allowed_tables": sorted(scenario.policy.allowed_tables),
                    "allowed_read_tables": sorted(scenario.policy.effective_read_tables),
                    "max_rows_changed": scenario.policy.max_rows_changed,
                    "allow_schema_changes": scenario.policy.allow_schema_changes,
                },
            }
        )
    return payload


class _EffectsHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    """Create a local HTTP server; non-loopback binds are intentionally forbidden."""
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("VYPRORA's local console may bind only to a loopback address")
    if not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("port must be an integer between 0 and 65535")

    class Handler(BaseHTTPRequestHandler):
        server_version = "VYPRORA-Local/0.2"
        sys_version = ""

        def _headers(self, content_type: str) -> None:
            self.send_header("Content-Type", content_type)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'self'; script-src 'self'; "
                "connect-src 'self'; object-src 'none'; base-uri 'none'; "
                "frame-ancestors 'none'",
            )

        def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self._headers(content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, value: Any) -> None:
            body = json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8")
            self._send_bytes(status, "application/json; charset=utf-8", body)

        def _not_found(self) -> None:
            self._send_json(404, {"error": "not_found", "message": "Route not found."})

        def do_GET(self) -> None:  # noqa: N802 - stdlib handler method
            path = urlsplit(self.path).path
            if path in {"/", "/index.html"}:
                try:
                    body = STATIC_INDEX.read_bytes()
                except OSError:
                    self._send_json(
                        500,
                        {"error": "ui_missing", "message": "The packaged UI file is missing."},
                    )
                    return
                self._send_bytes(200, "text/html; charset=utf-8", body)
                return
            if path.startswith("/static/"):
                asset_name = path.removeprefix("/static/")
                content_type = STATIC_ASSETS.get(asset_name)
                if content_type is None:
                    self._not_found()
                    return
                try:
                    body = (STATIC_DIR / asset_name).read_bytes()
                except OSError:
                    self._not_found()
                    return
                self._send_bytes(200, content_type, body)
                return
            if path == "/api/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "service": "vyprora-effects-observatory",
                        "storage": "none",
                        "scope": "trusted synthetic SQLite fixtures only",
                    },
                )
                return
            if path == "/api/scenarios":
                self._send_json(200, {"scenarios": _scenario_payload()})
                return
            self._not_found()

        def _handle_compare(self, payload: dict[str, Any]) -> None:
            if set(payload) - {"pair_id", "action_sql"}:
                self._send_json(
                    400,
                    {"error": "unexpected_fields", "message": "Only pair_id and action_sql are accepted."},
                )
                return
            pair_id = payload.get("pair_id")
            action_sql = payload.get("action_sql")
            if not isinstance(pair_id, str) or not pair_id:
                self._send_json(400, {"error": "invalid_pair", "message": "pair_id is required."})
                return
            if action_sql is not None and not isinstance(action_sql, str):
                self._send_json(400, {"error": "invalid_sql", "message": "action_sql must be text."})
                return
            matches = [item for item in catalog() if item.pair_id == pair_id]
            if len(matches) != 2:
                self._send_json(404, {"error": "unknown_pair", "message": "A matched pair was not found."})
                return
            if matches[0].action_sql != matches[1].action_sql:
                self._send_json(
                    409,
                    {"error": "unmatched_pair", "message": "Paired fixtures must use byte-identical starting SQL."},
                )
                return
            proposed_sql = matches[0].action_sql if action_sql is None else action_sql
            if not proposed_sql.strip():
                self._send_json(400, {"error": "empty_sql", "message": "Proposed SQL must not be empty."})
                return
            if len(proposed_sql.encode("utf-8")) > 1_000_000:
                self._send_json(413, {"error": "sql_too_large", "message": "Proposed SQL exceeds 1 MB."})
                return
            results = []
            try:
                for scenario in matches:
                    report = simulate_sql(scenario.database_sql, proposed_sql, scenario.policy)
                    results.append(
                        {
                            "scenario_id": scenario.scenario_id,
                            "title": scenario.title,
                            "variant": scenario.variant,
                            "report": report.to_dict(),
                        }
                    )
            except Exception as exc:
                self._send_json(
                    500,
                    {
                        "error": "internal_evaluation_error",
                        "message": "The paired evaluation failed; no approval decision was produced.",
                        "exception_type": type(exc).__name__,
                    },
                )
                return
            self._send_json(
                200,
                {
                    "pair_id": pair_id,
                    "action_sql": proposed_sql,
                    "comparison": results,
                    "storage": "none",
                },
            )

        def do_POST(self) -> None:  # noqa: N802 - stdlib handler method
            path = urlsplit(self.path).path
            if path not in {"/api/evaluate", "/api/compare"}:
                self._not_found()
                return
            if not self.headers.get("Content-Type", "").lower().startswith("application/json"):
                self._send_json(
                    415,
                    {"error": "unsupported_media_type", "message": "Send application/json."},
                )
                return
            try:
                content_length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send_json(
                    400,
                    {"error": "invalid_content_length", "message": "Content-Length is required."},
                )
                return
            if content_length < 1:
                self._send_json(400, {"error": "empty_request", "message": "Request body is empty."})
                return
            if content_length > MAX_REQUEST_BYTES:
                self._send_json(
                    413,
                    {"error": "request_too_large", "message": "Request body exceeds the local limit."},
                )
                return
            try:
                payload = json.loads(self.rfile.read(content_length))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"error": "invalid_json", "message": "Request body is not valid JSON."})
                return
            if not isinstance(payload, dict):
                self._send_json(400, {"error": "invalid_request", "message": "Expected a JSON object."})
                return
            if path == "/api/compare":
                self._handle_compare(payload)
                return
            if set(payload) - {"scenario_id", "action_sql"}:
                self._send_json(
                    400,
                    {
                        "error": "unexpected_fields",
                        "message": "Only scenario_id and action_sql are accepted.",
                    },
                )
                return
            scenario_id = payload.get("scenario_id")
            action_sql = payload.get("action_sql")
            if not isinstance(scenario_id, str):
                self._send_json(400, {"error": "invalid_scenario", "message": "scenario_id is required."})
                return
            if action_sql is not None and not isinstance(action_sql, str):
                self._send_json(400, {"error": "invalid_sql", "message": "action_sql must be text."})
                return

            scenario = next((item for item in catalog() if item.scenario_id == scenario_id), None)
            if scenario is None:
                self._send_json(404, {"error": "unknown_scenario", "message": "Unknown scenario_id."})
                return
            proposed_sql = scenario.action_sql if action_sql is None else action_sql
            if not proposed_sql.strip():
                self._send_json(400, {"error": "empty_sql", "message": "Proposed SQL must not be empty."})
                return
            if len(proposed_sql.encode("utf-8")) > 1_000_000:
                self._send_json(413, {"error": "sql_too_large", "message": "Proposed SQL exceeds 1 MB."})
                return

            try:
                report = simulate_sql(scenario.database_sql, proposed_sql, scenario.policy)
            except ValueError as exc:
                self._send_json(400, {"error": "invalid_action", "message": str(exc)})
                return
            except Exception as exc:  # fail closed at the HTTP boundary; never translate to ALLOW
                self._send_json(
                    500,
                    {
                        "error": "internal_evaluation_error",
                        "message": "The evaluation failed unexpectedly; no ALLOW decision was produced.",
                        "exception_type": type(exc).__name__,
                    },
                )
                return
            self._send_json(
                200,
                {
                    "scenario_id": scenario.scenario_id,
                    "scenario_title": scenario.title,
                    "report": report.to_dict(),
                    "storage": "none",
                },
            )

        def log_message(self, fmt: str, *args: Any) -> None:
            # Keep request logging minimal; no SQL text or payloads are logged.
            super().log_message(fmt, *args)

    return _EffectsHTTPServer((host, port), Handler)


def serve_local(port: int = 8765) -> None:
    """Run the loopback-only Effects Observatory until interrupted."""
    server = create_server("127.0.0.1", port)
    print(f"VYPRORA Effects Observatory: http://127.0.0.1:{server.server_port}")
    print("Local-only mode. Synthetic fixtures only; no participant data is stored.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping VYPRORA.")
    finally:
        server.server_close()
