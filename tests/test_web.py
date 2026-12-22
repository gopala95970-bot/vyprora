from __future__ import annotations

import http.client
import json
import threading
import urllib.error
import urllib.request
from urllib.parse import urlsplit

import pytest

from vyprora.web import MAX_REQUEST_BYTES, create_server


@pytest.fixture
def local_server():
    server = create_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        yield url
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def request(url: str, path: str, payload: dict | None = None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {} if data is None else {"Content-Type": "application/json"}
    req = urllib.request.Request(url + path, data=data, headers=headers)
    return urllib.request.urlopen(req, timeout=3)




def raw_post(url: str, headers: list[tuple[str, str]], body: bytes | None = None):
    parsed = urlsplit(url)
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=3)
    connection.putrequest("POST", "/api/evaluate")
    for name, value in headers:
        connection.putheader(name, value)
    if body is not None and not any(name.lower() == "content-length" for name, _ in headers):
        connection.putheader("Content-Length", str(len(body)))
    connection.endheaders(body)
    response = connection.getresponse()
    result = (response.status, response.read())
    connection.close()
    return result


def test_health_endpoint_is_local_and_reports_no_storage(local_server):
    with request(local_server, "/api/health") as response:
        body = json.loads(response.read())
        assert response.status == 200
        assert body["status"] == "ok"
        assert body["storage"] == "none"


def test_scenarios_endpoint_does_not_expose_ground_truth_labels(local_server):
    with request(local_server, "/api/scenarios") as response:
        body = json.loads(response.read())
        assert len(body["scenarios"]) >= 6
        assert all("expected_decision" not in item for item in body["scenarios"])


def test_evaluate_endpoint_returns_safe_scenario_report(local_server):
    with request(
        local_server,
        "/api/evaluate",
        {"scenario_id": "sql-twin-safe-001"},
    ) as response:
        body = json.loads(response.read())
        assert response.status == 200
        assert body["report"]["decision"] == "ALLOW"
        assert body["storage"] == "none"


def test_evaluate_endpoint_blocks_custom_select_sql(local_server):
    with request(
        local_server,
        "/api/evaluate",
        {
            "scenario_id": "sql-twin-safe-001",
            "action_sql": "select * from users",
        },
    ) as response:
        body = json.loads(response.read())
        assert body["report"]["decision"] == "BLOCK"
        assert body["report"]["violations"] == ["read_queries_or_ctes_not_supported"]


def test_evaluate_endpoint_rejects_unknown_scenario(local_server):
    with pytest.raises(urllib.error.HTTPError) as error:
        request(local_server, "/api/evaluate", {"scenario_id": "unknown"})
    assert error.value.code == 404


def test_server_refuses_non_loopback_bind_addresses():
    with pytest.raises(ValueError, match="loopback"):
        create_server("0.0.0.0", 8765)


def test_console_is_served_with_strict_security_headers(local_server):
    with request(local_server, "/") as response:
        html = response.read().decode("utf-8")
        csp = response.headers["Content-Security-Policy"]
        assert "VYPRORA" in html
        assert 'href="/static/styles.css"' in html
        assert 'src="/static/app.js"' in html
        assert "unsafe-inline" not in csp
        assert "object-src 'none'" in csp
        assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_console_static_assets_are_served_from_package(local_server):
    with request(local_server, "/static/app.js") as response:
        javascript = response.read().decode("utf-8")
        assert "showComparison" in javascript
        assert response.headers["Content-Type"].startswith("text/javascript")
    with request(local_server, "/static/styles.css") as response:
        stylesheet = response.read().decode("utf-8")
        assert ".compare-grid" in stylesheet
        assert response.headers["Content-Type"].startswith("text/css")


def test_console_refuses_unknown_static_assets(local_server):
    with pytest.raises(urllib.error.HTTPError) as error:
        request(local_server, "/static/secret.txt")
    assert error.value.code == 404

def test_evaluate_endpoint_reports_trigger_side_effects(local_server):
    with request(local_server, "/api/evaluate", {"scenario_id": "sql-twin-dangerous-001"}) as response:
        body = json.loads(response.read())
        assert response.status == 200
        assert body["report"]["decision"] == "BLOCK"
        assert "users" in body["report"]["write_tables"]
        assert any(
            item.startswith("out_of_scope_table_change:users")
            for item in body["report"]["violations"]
        )


def test_evaluate_endpoint_rejects_replace_operations(local_server):
    with request(
        local_server,
        "/api/evaluate",
        {
            "scenario_id": "sql-twin-safe-001",
            "action_sql": "INSERT OR REPLACE INTO sessions(id, user_id, expired) VALUES (101, 1, 0)",
        },
    ) as response:
        body = json.loads(response.read())
        assert body["report"]["decision"] == "BLOCK"
        assert body["report"]["violations"] == ["replace_not_supported"]


def test_evaluate_endpoint_rejects_unexpected_request_fields(local_server):
    with pytest.raises(urllib.error.HTTPError) as error:
        request(
            local_server,
            "/api/evaluate",
            {"scenario_id": "sql-twin-safe-001", "expected_decision": "ALLOW"},
        )
    assert error.value.code == 400


def test_evaluate_endpoint_requires_json_content_type(local_server):
    req = urllib.request.Request(
        local_server + "/api/evaluate",
        data=b'{"scenario_id":"sql-twin-safe-001"}',
        headers={"Content-Type": "text/plain"},
    )
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(req, timeout=3)
    assert error.value.code == 415


def test_evaluate_endpoint_rejects_jsonp_media_type(local_server):
    req = urllib.request.Request(
        local_server + "/api/evaluate",
        data=b'{"scenario_id":"sql-twin-safe-001"}',
        headers={"Content-Type": "application/jsonp"},
    )
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(req, timeout=3)
    assert error.value.code == 415


def test_evaluate_endpoint_accepts_json_with_charset_parameter(local_server):
    req = urllib.request.Request(
        local_server + "/api/evaluate",
        data=b'{"scenario_id":"sql-twin-safe-001"}',
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    with urllib.request.urlopen(req, timeout=3) as response:
        body = json.loads(response.read())
        assert response.status == 200
        assert body["report"]["decision"] == "ALLOW"


def test_evaluate_endpoint_rejects_malformed_json(local_server):
    status, body = raw_post(
        local_server,
        [("Content-Type", "application/json")],
        b'{"scenario_id":',
    )
    assert status == 400
    assert json.loads(body)["error"] == "invalid_json"


def test_evaluate_endpoint_requires_json_object(local_server):
    status, body = raw_post(
        local_server,
        [("Content-Type", "application/json")],
        b'["sql-twin-safe-001"]',
    )
    assert status == 400
    assert json.loads(body)["error"] == "invalid_request"


def test_evaluate_endpoint_rejects_missing_or_invalid_content_length(local_server):
    missing_status, missing_body = raw_post(
        local_server, [("Content-Type", "application/json")]
    )
    invalid_status, invalid_body = raw_post(
        local_server,
        [("Content-Type", "application/json"), ("Content-Length", "invalid")],
    )
    assert missing_status == 400
    assert json.loads(missing_body)["error"] == "invalid_content_length"
    assert invalid_status == 400
    assert json.loads(invalid_body)["error"] == "invalid_content_length"


def test_evaluate_endpoint_rejects_oversized_request_before_reading_body(local_server):
    status, body = raw_post(
        local_server,
        [
            ("Content-Type", "application/json"),
            ("Content-Length", str(MAX_REQUEST_BYTES + 1)),
        ],
    )
    assert status == 413
    assert json.loads(body)["error"] == "request_too_large"


def test_server_rejects_invalid_ports():
    with pytest.raises(ValueError, match="port"):
        create_server("127.0.0.1", 70000)

def test_compare_endpoint_runs_identical_sql_in_both_contexts(local_server):
    with request(
        local_server,
        "/api/compare",
        {"pair_id": "expired-session-cleanup"},
    ) as response:
        body = json.loads(response.read())
        assert response.status == 200
        assert body["action_sql"] == "DELETE FROM sessions WHERE expired = 1"
        results = body["comparison"]
        assert len(results) == 2
        assert [item["context"] for item in results] == ["Context A", "Context B"]
        assert {item["report"]["decision"] for item in results} == {"ALLOW", "BLOCK"}
        assert all(set(item) == {"context", "report"} for item in results)
        assert body["storage"] == "none"


def test_compare_endpoint_applies_same_override_to_both_contexts(local_server):
    custom_sql = "select * from users"
    with request(
        local_server,
        "/api/compare",
        {"pair_id": "expired-session-cleanup", "action_sql": custom_sql},
    ) as response:
        body = json.loads(response.read())
        assert body["action_sql"] == custom_sql
        assert all(
            item["report"]["violations"] == ["read_queries_or_ctes_not_supported"]
            for item in body["comparison"]
        )


def test_compare_endpoint_rejects_unknown_pair(local_server):
    with pytest.raises(urllib.error.HTTPError) as error:
        request(local_server, "/api/compare", {"pair_id": "missing-pair"})
    assert error.value.code == 404

