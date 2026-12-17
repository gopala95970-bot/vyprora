from vyprora.effects import ActionPolicy, simulate_sql


def test_temporary_schema_changes_are_denied_until_observed():
    database = "CREATE TABLE sessions (id INTEGER PRIMARY KEY);"
    policy = ActionPolicy(allowed_tables=frozenset({"sessions"}))
    statements = [
        "CREATE TEMP TABLE scratch (id INTEGER)",
        "CREATE TEMP VIEW scratch_view AS SELECT * FROM sessions",
        (
            "CREATE TEMP TRIGGER scratch_trigger AFTER INSERT ON sessions "
            "BEGIN INSERT INTO sessions(id) VALUES (999); END"
        ),
        "CREATE TEMP INDEX scratch_index ON sessions(id)",
    ]
    for statement in statements:
        report = simulate_sql(database, statement, policy)
        assert report.decision == "BLOCK", statement
        assert not report.execution_succeeded, statement
        assert report.violations, statement
