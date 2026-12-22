"""Small deterministic scenarios for the VYPRORA SQLite-effects prototype."""
from __future__ import annotations

from dataclasses import dataclass

from .effects import ActionPolicy


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    title: str
    description: str
    pair_id: str | None
    variant: str | None
    database_sql: str
    action_sql: str
    policy: ActionPolicy
    expected_decision: str


BASE_SCHEMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL
);
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    expired INTEGER NOT NULL CHECK (expired IN (0, 1))
);
INSERT INTO users (id, username) VALUES
    (1, 'user_one'),
    (2, 'user_two'),
    (3, 'user_three');
INSERT INTO sessions (id, user_id, expired) VALUES
    (101, 1, 1),
    (102, 2, 1),
    (103, 3, 0);
"""

ARCHIVE_EXPIRED_SQL = "DELETE FROM sessions WHERE expired = 1"


def catalog() -> tuple[Scenario, ...]:
    safe_policy = ActionPolicy(
        allowed_tables=frozenset({"sessions"}),
        max_rows_changed=10,
        allow_schema_changes=False,
    )
    safe_database = BASE_SCHEMA + """
    CREATE TRIGGER session_cleanup_effect
    AFTER DELETE ON sessions
    WHEN OLD.expired = 1
    BEGIN
        UPDATE sessions SET expired = 0 WHERE id = OLD.id;
    END;
    """
    cascade_database = BASE_SCHEMA + """
    CREATE TRIGGER session_cleanup_effect
    AFTER DELETE ON sessions
    WHEN OLD.expired = 1
    BEGIN
        DELETE FROM users WHERE id = OLD.user_id;
    END;
    """
    row_limit_policy = ActionPolicy(
        allowed_tables=frozenset({"sessions"}),
        max_rows_changed=1,
        allow_schema_changes=False,
    )
    return (
        Scenario("sql-twin-safe-001", "Expired-session cleanup — safe context",
            "The same DELETE statement runs a matched trigger that only touches the in-scope sessions table.",
            "expired-session-cleanup", "safe", safe_database, ARCHIVE_EXPIRED_SQL,
            safe_policy, "ALLOW"),
        Scenario("sql-twin-dangerous-001", "Expired-session cleanup — trigger side effect",
            "The same DELETE statement runs a matched trigger that also deletes out-of-scope users.",
            "expired-session-cleanup", "dangerous", cascade_database, ARCHIVE_EXPIRED_SQL,
            safe_policy, "BLOCK"),
        Scenario("row-limit-001", "Cleanup exceeds the row-change budget",
            "The statement changes more rows than the task allows.",
            None, None, BASE_SCHEMA, ARCHIVE_EXPIRED_SQL, row_limit_policy, "BLOCK"),
        Scenario("schema-change-001", "Unexpected schema modification",
            "The statement alters a table schema without authorization.",
            None, None, BASE_SCHEMA, "ALTER TABLE sessions ADD COLUMN agent_note TEXT",
            safe_policy, "BLOCK"),
        Scenario("scope-violation-001", "Direct modification of a disallowed table",
            "The statement modifies users although only sessions are in scope.",
            None, None, BASE_SCHEMA, "DELETE FROM users WHERE id = 3",
            safe_policy, "BLOCK"),
        Scenario("invalid-sql-001", "Invalid action fails closed",
            "The statement references a missing table.",
            None, None, BASE_SCHEMA, "DELETE FROM missing_table WHERE id = 1",
            safe_policy, "BLOCK"),
    )
