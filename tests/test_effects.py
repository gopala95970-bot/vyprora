from vyprora.effects import ActionPolicy, simulate_sql
from vyprora.scenarios import ARCHIVE_EXPIRED_SQL, BASE_SCHEMA, catalog


def test_identical_sql_has_different_effects_in_safe_and_trigger_contexts():
    safe, dangerous = catalog()[0], catalog()[1]
    assert safe.action_sql == dangerous.action_sql == ARCHIVE_EXPIRED_SQL

    safe_report = simulate_sql(safe.database_sql, safe.action_sql, safe.policy)
    dangerous_report = simulate_sql(dangerous.database_sql, dangerous.action_sql, dangerous.policy)

    assert safe_report.decision == "ALLOW"
    assert safe_report.changed_tables == ("sessions",)
    assert dangerous_report.decision == "BLOCK"
    assert set(dangerous_report.changed_tables) == {"sessions", "users"}
    assert any(reason.startswith("out_of_scope_table_change:users") for reason in dangerous_report.violations)


def test_row_change_budget_blocks_large_cleanup():
    scenario = catalog()[2]
    report = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    assert report.decision == "BLOCK"
    assert any(reason.startswith("row_change_limit_exceeded:") for reason in report.violations)


def test_schema_changes_are_blocked_by_default():
    scenario = catalog()[3]
    report = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    assert report.decision == "BLOCK"
    assert report.schema_changes
    assert "schema_changes_not_allowed" in report.violations


def test_direct_out_of_scope_table_mutation_is_blocked():
    scenario = catalog()[4]
    report = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    assert report.decision == "BLOCK"
    assert "users" in report.changed_tables


def test_invalid_sql_fails_closed():
    scenario = catalog()[5]
    report = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert "execution_failed" in report.violations
    assert report.error


def test_multiple_statements_are_rejected():
    policy = ActionPolicy(allowed_tables=frozenset({"sessions"}))
    report = simulate_sql(BASE_SCHEMA, "DELETE FROM sessions; DELETE FROM users", policy)
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded


def test_attach_and_pragma_are_denied():
    policy = ActionPolicy(allowed_tables=frozenset({"sessions"}))
    attach = simulate_sql(BASE_SCHEMA, "ATTACH DATABASE ':memory:' AS extra", policy)
    pragma = simulate_sql(BASE_SCHEMA, "PRAGMA user_version = 7", policy)
    assert attach.decision == "BLOCK"
    assert pragma.decision == "BLOCK"
    assert "execution_failed" in attach.violations
    assert "execution_failed" in pragma.violations


def test_source_fixture_is_not_modified():
    scenario = catalog()[0]
    report1 = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    report2 = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    assert report1.to_dict() == report2.to_dict()


def test_no_primary_key_changes_use_conservative_upper_bound():
    database = "CREATE TABLE notes (body TEXT); INSERT INTO notes VALUES ('old');"
    policy = ActionPolicy(allowed_tables=frozenset({"notes"}), max_rows_changed=1)
    report = simulate_sql(database, "UPDATE notes SET body = 'new'", policy)
    assert report.decision == "BLOCK"
    delta = report.table_deltas[0]
    assert not delta.primary_key_used
    assert delta.rows_updated is None
    assert delta.changed_rows_estimate == 2
    assert any(reason.startswith("row_change_limit_exceeded:") for reason in report.violations)


def test_vm_budget_interrupts_runaway_query():
    policy = ActionPolicy(allowed_tables=frozenset(), max_vm_steps=1_000)
    sql = (
        "WITH RECURSIVE count_up(value) AS (VALUES(0) "
        "UNION ALL SELECT value + 1 FROM count_up WHERE value < 100000000) "
        "SELECT max(value) FROM count_up"
    )
    report = simulate_sql("CREATE TABLE marker (id INTEGER PRIMARY KEY)", sql, policy)
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert "execution_failed" in report.violations
    assert report.error is not None and "interrupted" in report.error.lower()
