from __future__ import annotations

import json
import sys

import pytest

from vyprora.cli import main, run_demo


def test_demo_returns_success_and_all_scenarios(capsys):
    assert run_demo() == 0
    output = capsys.readouterr().out
    assert "6/6 scenarios matched expected labels." in output


def test_demo_json_is_machine_readable(capsys):
    assert run_demo(as_json=True) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] == 6
    assert payload["failed"] == 0
    assert "not a security boundary" in payload["scope_warning"]


def test_serve_command_dispatches_selected_port(monkeypatch):
    calls = []
    monkeypatch.setattr("vyprora.web.serve_local", lambda port: calls.append(port))
    monkeypatch.setattr(sys, "argv", ["vyprora", "serve", "--port", "8766"])
    assert main() == 0
    assert calls == [8766]


def test_cli_rejects_out_of_range_server_port(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["vyprora", "serve", "--port", "70000"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2


def test_cli_exposes_package_version(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["vyprora", "--version"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 0
    assert capsys.readouterr().out.strip() == "vyprora 0.2.0"
