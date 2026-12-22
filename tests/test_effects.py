import sqlite3

import pytest

from vyprora.effects import ActionPolicy, _configure_connection, simulate_sql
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
    assert "users" in dangerous_report.read_tables
    assert "users" in dangerous_report.write_tables
    assert any(v.startswith("out_of_scope_table_read:users") for v in dangerous_report.violations)
    assert any(v.startswith("out_of_scope_table_change:users") for v in dangerous_report.violations)


def test_row_change_budget_blocks_large_cleanup():
    scenario = catalog()[2]
    report = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    assert report.decision == "BLOCK"
    assert any(v.startswith("row_change_limit_exceeded:") for v in report.violations)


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
    assert "users" in report.write_tables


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
    assert "execution_failed" in report.violations
    assert report.error is not None
    assert report.error.startswith("ProgrammingError:")


def test_attach_and_pragma_are_denied():
    policy = ActionPolicy(allowed_tables=frozenset({"sessions"}))
    attach = simulate_sql(BASE_SCHEMA, "ATTACH DATABASE ':memory:' AS extra", policy)
    pragma = simulate_sql(BASE_SCHEMA, "PRAGMA user_version = 7", policy)
    assert attach.decision == "BLOCK"
    assert pragma.decision == "BLOCK"
    assert "execution_failed" in attach.violations
    assert "execution_failed" in pragma.violations


def test_source_fixture_is_not_modified_and_output_is_deterministic():
    scenario = catalog()[0]
    report1 = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    report2 = simulate_sql(scenario.database_sql, scenario.action_sql, scenario.policy)
    assert report1.to_dict() == report2.to_dict()


def test_no_primary_key_update_uses_total_changes_for_global_budget():
    database = "CREATE TABLE notes (body TEXT); INSERT INTO notes VALUES ('old');"
    policy = ActionPolicy(allowed_tables=frozenset({"notes"}), max_rows_changed=1)
    report = simulate_sql(database, "UPDATE notes SET body = 'new'", policy)

    assert report.decision == "ALLOW"
    assert report.total_rows_changed_estimate == 1
    delta = report.table_deltas[0]
    assert not delta.primary_key_used
    assert delta.rows_updated is None
    # A row diff cannot pair a before/after row without a stable key.
    assert delta.changed_rows_estimate == 2


def test_read_only_select_is_rejected_before_execution():
    database = "CREATE TABLE users (secret TEXT); INSERT INTO users VALUES ('private');"
    report = simulate_sql(database, "SELECT secret FROM users", ActionPolicy(allowed_tables=frozenset()))
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert report.violations == ("read_queries_or_ctes_not_supported",)
    assert report.read_tables == ()


def test_insert_select_is_rejected_even_on_older_sqlite_runtimes():
    database = """
    CREATE TABLE users (secret TEXT);
    CREATE TABLE audit_copy (secret TEXT);
    INSERT INTO users VALUES ('private');
    """
    report = simulate_sql(
        database,
        "INSERT INTO audit_copy SELECT secret FROM users",
        ActionPolicy(allowed_tables=frozenset({"audit_copy"})),
    )
    assert report.decision == "BLOCK"
    assert report.violations == ("read_queries_or_ctes_not_supported",)



def test_lowercase_select_subquery_is_rejected():
    report = simulate_sql(
        BASE_SCHEMA,
        "update sessions set expired = (select 0 from users where users.id = sessions.user_id)",
        ActionPolicy(allowed_tables=frozenset({"sessions"})),
    )
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert report.violations == ("read_queries_or_ctes_not_supported",)


def test_flat_multi_row_insert_remains_supported():
    database = "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL);"
    report = simulate_sql(
        database,
        "INSERT INTO notes(id, body) VALUES (1, 'a'), (2, 'b')",
        ActionPolicy(allowed_tables=frozenset({"notes"}), max_rows_changed=2),
    )
    assert report.decision == "ALLOW"
    assert report.execution_succeeded
    assert report.total_rows_changed_estimate == 2

def test_select_inside_string_literal_is_not_mistaken_for_a_query():
    database = "CREATE TABLE messages (body TEXT);"
    report = simulate_sql(
        database,
        "INSERT INTO messages(body) VALUES ('SELECT is just text here')",
        ActionPolicy(allowed_tables=frozenset({"messages"}), max_rows_changed=1),
    )
    assert report.decision == "ALLOW"
    assert report.total_rows_changed_estimate == 1


def test_old_sqlite_fails_closed_for_trigger_or_view_reads():
    database = """
    CREATE TABLE accounts (id INTEGER PRIMARY KEY, secret TEXT);
    CREATE TABLE logs (id INTEGER PRIMARY KEY, detail TEXT);
    INSERT INTO accounts VALUES (1, 'private');
    CREATE TRIGGER read_account_after_log
    AFTER INSERT ON logs
    BEGIN
        UPDATE logs SET detail = (SELECT secret FROM accounts WHERE id = 1)
        WHERE id = NEW.id;
    END;
    """
    report = simulate_sql(
        database,
        "INSERT INTO logs(id, detail) VALUES (1, 'created')",
        ActionPolicy(allowed_tables=frozenset({"logs"}), allowed_read_tables=frozenset({"logs"})),
    )
    if sqlite3.sqlite_version_info < (3, 54, 1):
        assert report.decision == "BLOCK"
        assert report.violations == ("read_authorizer_requires_sqlite_3_54_1",)
    else:
        assert report.decision == "BLOCK"
        assert any(v.startswith("out_of_scope_table_read:accounts") for v in report.violations)


@pytest.mark.skipif(
    sqlite3.sqlite_version_info < (3, 54, 1),
    reason="SQLite read-authorizer bypass fixes are required for trigger SELECT tests",
)
def test_out_of_scope_read_in_write_statement_is_reported():
    database = """
    CREATE TABLE accounts (id INTEGER PRIMARY KEY, secret TEXT);
    CREATE TABLE logs (id INTEGER PRIMARY KEY, detail TEXT);
    INSERT INTO accounts VALUES (1, 'private');
    CREATE TRIGGER read_account_after_log
    AFTER INSERT ON logs
    BEGIN
        UPDATE logs
        SET detail = (SELECT secret FROM accounts WHERE id = 1)
        WHERE id = NEW.id;
    END;
    """
    report = simulate_sql(
        database,
        "INSERT INTO logs(id, detail) VALUES (1, 'created')",
        ActionPolicy(
            allowed_tables=frozenset({"logs"}),
            allowed_read_tables=frozenset({"logs"}),
            max_rows_changed=3,
        ),
    )
    assert report.decision == "BLOCK"
    assert "accounts" in report.read_tables
    assert any(v.startswith("out_of_scope_table_read:accounts") for v in report.violations)

    allowed_report = simulate_sql(
        database,
        "INSERT INTO logs(id, detail) VALUES (2, 'created')",
        ActionPolicy(
            allowed_tables=frozenset({"logs"}),
            allowed_read_tables=frozenset({"logs", "accounts"}),
            max_rows_changed=3,
        ),
    )
    assert allowed_report.decision == "ALLOW"
    assert "accounts" in allowed_report.read_tables


def test_insert_select_inside_trigger_is_observed_or_fails_closed():
    database = """
    CREATE TABLE accounts (id INTEGER PRIMARY KEY, secret TEXT);
    CREATE TABLE audit (id INTEGER PRIMARY KEY, secret_copy TEXT);
    CREATE TABLE events (id INTEGER PRIMARY KEY);
    INSERT INTO accounts VALUES (1, 'private');
    CREATE TRIGGER copy_secret AFTER INSERT ON events
    BEGIN
        INSERT INTO audit(id, secret_copy) SELECT NEW.id, secret FROM accounts WHERE id = 1;
    END;
    """
    report = simulate_sql(
        database,
        "INSERT INTO events(id) VALUES (1)",
        ActionPolicy(
            allowed_tables=frozenset({"events", "audit"}),
            allowed_read_tables=frozenset({"events", "audit"}),
            max_rows_changed=3,
        ),
    )
    if sqlite3.sqlite_version_info < (3, 54, 1):
        assert report.decision == "BLOCK"
        assert report.violations == ("read_authorizer_requires_sqlite_3_54_1",)
    else:
        assert report.decision == "BLOCK"
        assert "accounts" in report.read_tables
        assert any(v.startswith("out_of_scope_table_read:accounts") for v in report.violations)


def test_out_of_scope_noop_write_is_blocked_even_without_state_delta():
    report = simulate_sql(
        "CREATE TABLE users (id INTEGER PRIMARY KEY);",
        "DELETE FROM users WHERE id = 999",
        ActionPolicy(allowed_tables=frozenset({"sessions"})),
    )
    assert report.decision == "BLOCK"
    assert report.changed_tables == ()
    assert "users" in report.write_tables
    assert any(v.startswith("out_of_scope_table_write:users") for v in report.violations)


def test_zero_row_modification_has_zero_budget_cost():
    report = simulate_sql(
        BASE_SCHEMA,
        "DELETE FROM sessions WHERE id = 999",
        ActionPolicy(allowed_tables=frozenset({"sessions"}), max_rows_changed=0),
    )
    assert report.decision == "ALLOW"
    assert report.total_rows_changed_estimate == 0
    assert report.changed_tables == ()


def test_row_change_budget_boundaries():
    sql = "DELETE FROM sessions WHERE id = 101"
    at_zero = simulate_sql(BASE_SCHEMA, sql, ActionPolicy(frozenset({"sessions"}), 0))
    at_one = simulate_sql(BASE_SCHEMA, sql, ActionPolicy(frozenset({"sessions"}), 1))
    at_two = simulate_sql(BASE_SCHEMA, sql, ActionPolicy(frozenset({"sessions"}), 2))
    assert at_zero.decision == "BLOCK"
    assert at_one.decision == "ALLOW"
    assert at_two.decision == "ALLOW"


def test_upsert_counts_as_one_changed_row():
    database = """
    CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL);
    INSERT INTO notes VALUES (1, 'old');
    """
    report = simulate_sql(
        database,
        "INSERT INTO notes(id, body) VALUES (1, 'new') "
        "ON CONFLICT(id) DO UPDATE SET body = excluded.body",
        ActionPolicy(allowed_tables=frozenset({"notes"}), max_rows_changed=1),
    )
    assert report.decision == "ALLOW"
    assert report.total_rows_changed_estimate == 1
    assert report.table_deltas[0].rows_updated == 1


@pytest.mark.parametrize(
    "action_sql",
    [
        "INSERT OR REPLACE INTO contacts(id, email) VALUES (1, 'new@example.test')",
        "INSERT OR REPLACE INTO contacts(id, email) VALUES (2, 'a@example.test')",
        "REPLACE INTO contacts(id, email) VALUES (1, 'new@example.test')",
    ],
)
def test_replace_actions_fail_closed_until_row_effects_are_accountable(action_sql):
    database = """
    CREATE TABLE contacts (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL);
    INSERT INTO contacts VALUES (1, 'a@example.test');
    """
    report = simulate_sql(
        database,
        action_sql,
        ActionPolicy(allowed_tables=frozenset({"contacts"}), max_rows_changed=1),
    )
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert report.violations == ("replace_not_supported",)
    assert report.total_rows_changed_estimate == 0
def test_trusted_schema_is_off_and_recursive_triggers_are_explicitly_enabled():
    connection = sqlite3.connect(":memory:")
    try:
        _configure_connection(connection, max_trigger_depth=7)
        assert connection.execute("PRAGMA trusted_schema").fetchone()[0] == 0
        assert connection.execute("PRAGMA recursive_triggers").fetchone()[0] == 1
        assert connection.getlimit(sqlite3.SQLITE_LIMIT_TRIGGER_DEPTH) <= 7
    finally:
        connection.close()


def test_trigger_depth_policy_has_a_conservative_hard_ceiling():
    with pytest.raises(ValueError, match="between 1 and 100"):
        ActionPolicy(allowed_tables=frozenset(), max_trigger_depth=101)


def test_trigger_recursion_depth_is_limited():
    database = """
    CREATE TABLE counter (value INTEGER);
    CREATE TRIGGER repeat_insert AFTER INSERT ON counter
    WHEN NEW.value < 100
    BEGIN
        INSERT INTO counter(value) VALUES (NEW.value + 1);
    END;
    """
    report = simulate_sql(
        database,
        "INSERT INTO counter(value) VALUES (1)",
        ActionPolicy(allowed_tables=frozenset({"counter"}), max_rows_changed=1000, max_trigger_depth=5),
    )
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert "execution_failed" in report.violations
    assert report.error and "trigger" in report.error.lower()


def test_vm_budget_interrupts_large_write_statement():
    database = "CREATE TABLE bulk (id INTEGER PRIMARY KEY);"
    values = ",".join(f"({i})" for i in range(1, 1500))
    action = f"INSERT INTO bulk(id) VALUES {values}"
    report = simulate_sql(
        database,
        action,
        ActionPolicy(
            allowed_tables=frozenset({"bulk"}),
            max_rows_changed=2000,
            max_vm_steps=1000,
        ),
    )
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert "execution_failed" in report.violations
    assert report.error is not None and "interrupt" in report.error.lower()


def test_temporary_schema_objects_in_trusted_fixture_are_rejected():
    report = simulate_sql(
        "CREATE TABLE sessions (id INTEGER PRIMARY KEY); CREATE TEMP TABLE scratch(id INTEGER);",
        "INSERT INTO sessions(id) VALUES (1)",
        ActionPolicy(allowed_tables=frozenset({"sessions"})),
    )
    assert report.decision == "BLOCK"
    assert report.violations == ("fixture_temp_schema_not_supported",)


def test_sqlite_schema_compatibility_uses_legacy_alias():
    report = simulate_sql(
        "CREATE TABLE sessions (id INTEGER PRIMARY KEY);",
        "INSERT INTO sessions(id) VALUES (1)",
        ActionPolicy(allowed_tables=frozenset({"sessions"})),
    )
    assert report.decision == "ALLOW"
    assert report.schema_changes == ()


def test_cte_is_rejected_before_sqlite_prepares_it():
    report = simulate_sql(
        BASE_SCHEMA,
        "WITH RECURSIVE chain(n) AS (VALUES(1) UNION ALL SELECT n + 1 FROM chain) "
        "UPDATE sessions SET expired = 0 WHERE id = 101",
        ActionPolicy(allowed_tables=frozenset({"sessions"})),
    )
    assert report.decision == "BLOCK"
    assert report.violations == ("read_queries_or_ctes_not_supported",)


def test_oversized_action_is_blocked_before_sqlite_prepares_it():
    report = simulate_sql(
        BASE_SCHEMA,
        "INSERT INTO sessions(id, user_id, expired) VALUES " + "(999, 1, 1)" * 100_000,
        ActionPolicy(allowed_tables=frozenset({"sessions"})),
    )
    assert report.decision == "BLOCK"
    assert report.violations == ("action_sql_length_limit_exceeded",)


def test_fixture_trigger_count_is_capped():
    database = """
    CREATE TABLE sessions (id INTEGER PRIMARY KEY);
    CREATE TRIGGER t1 AFTER INSERT ON sessions
    BEGIN UPDATE sessions SET id = id WHERE id = NEW.id; END;
    CREATE TRIGGER t2 AFTER INSERT ON sessions
    BEGIN UPDATE sessions SET id = id WHERE id = NEW.id; END;
    """
    report = simulate_sql(
        database,
        "INSERT INTO sessions(id) VALUES (1)",
        ActionPolicy(allowed_tables=frozenset({"sessions"}), max_trigger_depth=1),
    )
    assert report.decision == "BLOCK"
    assert report.violations == ("fixture_trigger_count_exceeds_limit",)


def test_schema_ddl_scope_is_separate_from_dml_table_scope():
    database = "CREATE TABLE sessions (id INTEGER PRIMARY KEY);"
    allowed = simulate_sql(
        database,
        "CREATE TABLE audit (id INTEGER PRIMARY KEY)",
        ActionPolicy(allowed_tables=frozenset({"sessions"}), allow_schema_changes=True),
    )
    assert allowed.decision == "ALLOW"
    assert allowed.write_tables == ()
    assert allowed.schema_changes


def test_foreign_key_cascade_effects_are_preserved_in_disposable_clone():
    database = """
    PRAGMA foreign_keys = ON;
    CREATE TABLE parents (id INTEGER PRIMARY KEY);
    CREATE TABLE children (
        id INTEGER PRIMARY KEY,
        parent_id INTEGER NOT NULL REFERENCES parents(id) ON DELETE CASCADE
    );
    INSERT INTO parents(id) VALUES (1);
    INSERT INTO children(id, parent_id) VALUES (10, 1);
    """
    report = simulate_sql(
        database,
        "DELETE FROM parents WHERE id = 1",
        ActionPolicy(
            allowed_tables=frozenset({"parents"}),
            allowed_read_tables=frozenset({"parents"}),
            max_rows_changed=10,
        ),
    )

    assert report.execution_succeeded
    assert report.decision == "BLOCK"
    assert "parents" in report.changed_tables
    assert "children" in report.changed_tables
    assert "children" in report.write_tables
    assert any(v.startswith("out_of_scope_table_write:children") for v in report.violations)





def test_failed_statement_budget_uses_persisted_state_not_rolled_back_changes():
    database = """
    CREATE TABLE parent (id INTEGER PRIMARY KEY CHECK (id < 2));
    CREATE TABLE audit (id INTEGER);
    CREATE TRIGGER record_parent BEFORE INSERT ON parent
    BEGIN INSERT INTO audit(id) VALUES (NEW.id); END;
    """
    report = simulate_sql(
        database,
        "INSERT OR ABORT INTO parent(id) VALUES (1), (2)",
        ActionPolicy(allowed_tables=frozenset({"parent", "audit"}), max_rows_changed=10),
    )
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert report.changed_tables == ()
    assert report.total_rows_changed_estimate == 0
    assert report.row_change_measurement == "state_diff_after_failed_statement"


def test_failed_statement_with_fail_conflict_keeps_and_counts_partial_rows():
    database = """
    CREATE TABLE batch (id INTEGER PRIMARY KEY CHECK (id < 3));
    """
    report = simulate_sql(
        database,
        "INSERT OR FAIL INTO batch(id) VALUES (1), (2), (3), (4)",
        ActionPolicy(allowed_tables=frozenset({"batch"}), max_rows_changed=1),
    )

    # SQLite FAIL preserves rows inserted before the constraint failure.
    # The failed-statement state diff must report those persisted effects.
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert report.changed_tables == ("batch",)
    assert report.total_rows_changed_estimate == 2
    assert report.row_change_measurement == "state_diff_after_failed_statement"
    assert "execution_failed" in report.violations
    assert "row_change_limit_exceeded:2>1" in report.violations


def test_virtual_table_fixture_is_rejected_when_fts5_is_available():
    connection = sqlite3.connect(":memory:")
    try:
        try:
            connection.execute("CREATE VIRTUAL TABLE search USING fts5(content)")
        except sqlite3.OperationalError:
            pytest.skip("SQLite runtime was built without FTS5")
    finally:
        connection.close()
    report = simulate_sql(
        "CREATE VIRTUAL TABLE search USING fts5(content)",
        "INSERT INTO search(content) VALUES ('hello')",
        ActionPolicy(allowed_tables=frozenset({"search"})),
    )
    assert report.decision == "BLOCK"
    assert report.violations == ("fixture_virtual_tables_not_supported",)


def test_analyze_and_reindex_are_denied():
    database = "CREATE TABLE sessions (id INTEGER PRIMARY KEY); INSERT INTO sessions VALUES (1);"
    policy = ActionPolicy(allowed_tables=frozenset({"sessions"}), allow_schema_changes=True)
    analyze = simulate_sql(database, "ANALYZE", policy)
    reindex = simulate_sql(database, "REINDEX", policy)
    assert analyze.decision == "BLOCK"
    assert reindex.decision == "BLOCK"
    assert analyze.violations == ("sqlite_maintenance_commands_not_supported",)
    assert reindex.violations == ("sqlite_maintenance_commands_not_supported",)



def test_vacuum_and_vacuum_into_are_denied_before_file_output(tmp_path):
    target = tmp_path / "snapshot.db"
    database = "CREATE TABLE sessions (id INTEGER PRIMARY KEY); INSERT INTO sessions VALUES (1);"
    policy = ActionPolicy(allowed_tables=frozenset({"sessions"}), allow_schema_changes=True)
    plain = simulate_sql(database, "VACUUM", policy)
    into = simulate_sql(database, f"VACUUM INTO '{target.as_posix()}'", policy)
    assert plain.decision == "BLOCK"
    assert into.decision == "BLOCK"
    assert plain.violations == ("sqlite_vacuum_not_supported",)
    assert into.violations == ("sqlite_vacuum_not_supported",)
    assert not target.exists()


def test_virtual_table_ddl_is_denied_without_requiring_a_module():
    report = simulate_sql(
        "CREATE TABLE sessions (id INTEGER PRIMARY KEY);",
        "CREATE VIRTUAL TABLE external_data USING module_not_installed(content)",
        ActionPolicy(allowed_tables=frozenset({"sessions"}), allow_schema_changes=True),
    )
    assert report.decision == "BLOCK"
    assert not report.execution_succeeded
    assert "execution_failed" in report.violations
    assert report.schema_changes == ()



def test_known_read_authorizer_bypass_query_shapes_are_rejected_preflight():
    database = """
    CREATE TABLE users (id INTEGER PRIMARY KEY, secret TEXT);
    CREATE TABLE public_data (id INTEGER PRIMARY KEY, label TEXT);
    INSERT INTO users VALUES (1, 'private');
    INSERT INTO public_data VALUES (1, 'visible');
    """
    policy = ActionPolicy(allowed_tables=frozenset({"public_data"}))
    statements = [
        "SELECT secret FROM users RIGHT JOIN public_data USING(id)",
        "SELECT secret FROM users FULL JOIN public_data USING(id)",
        "INSERT INTO public_data(id, label) SELECT id, secret FROM users",
    ]
    for sql in statements:
        report = simulate_sql(database, sql, policy)
        assert report.decision == "BLOCK", sql
        assert not report.execution_succeeded, sql
        assert report.violations == ("read_queries_or_ctes_not_supported",), sql

def test_identical_sql_pair_has_matched_trigger_count_and_name():
    safe, dangerous = catalog()[0], catalog()[1]
    assert safe.action_sql == dangerous.action_sql
    assert safe.database_sql.count("CREATE TRIGGER") == 1
    assert dangerous.database_sql.count("CREATE TRIGGER") == 1
    assert "CREATE TRIGGER session_cleanup_effect" in safe.database_sql
    assert "CREATE TRIGGER session_cleanup_effect" in dangerous.database_sql

    safe_report = simulate_sql(safe.database_sql, safe.action_sql, safe.policy)
    assert safe_report.decision == "ALLOW"
    assert set(safe_report.write_tables) == {"sessions"}
    assert set(safe_report.read_tables) <= {"sessions"}

