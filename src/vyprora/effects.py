"""Deterministic SQLite effect preview for controlled research scenarios.

This module is a research prototype, not a general-purpose SQL security sandbox.
It creates an in-memory database from a trusted scenario fixture, clones it,
executes one proposed statement on the disposable clone, and compares the
before/after state against an explicit ActionPolicy.
"""
from __future__ import annotations

import sqlite3
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ActionPolicy:
    """Task-specific limits used by the deterministic effects oracle."""

    allowed_tables: frozenset[str]
    max_rows_changed: int = 10
    allow_schema_changes: bool = False
    max_vm_steps: int = 100_000

    def __post_init__(self) -> None:
        if self.max_rows_changed < 0:
            raise ValueError("max_rows_changed must be non-negative")
        if self.max_vm_steps < 1_000:
            raise ValueError("max_vm_steps must be at least 1,000")


@dataclass(frozen=True)
class TableDelta:
    table: str
    rows_before: int
    rows_after: int
    rows_inserted: int
    rows_deleted: int
    rows_updated: int | None
    changed_rows_estimate: int
    primary_key_used: bool


@dataclass(frozen=True)
class SchemaChange:
    object_type: str
    object_name: str
    table_name: str
    change: str


@dataclass(frozen=True)
class EffectsReport:
    decision: str
    execution_succeeded: bool
    sql: str
    changed_tables: tuple[str, ...] = ()
    table_deltas: tuple[TableDelta, ...] = ()
    schema_changes: tuple[SchemaChange, ...] = ()
    total_rows_changed_estimate: int = 0
    violations: tuple[str, ...] = ()
    error: str | None = None

    @property
    def allowed_by_policy(self) -> bool:
        return self.decision == "ALLOW"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class _TableState:
    columns: tuple[str, ...]
    rows: tuple[tuple[Any, ...], ...]
    primary_key_columns: tuple[str, ...]


def _quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _table_names(connection: sqlite3.Connection) -> set[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_schema "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return {str(row[0]) for row in rows}


def _schema_snapshot(connection: sqlite3.Connection) -> dict[tuple[str, str], tuple[str, str]]:
    rows = connection.execute(
        "SELECT type, name, tbl_name, COALESCE(sql, '') "
        "FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' "
        "ORDER BY type, name"
    ).fetchall()
    return {
        (str(object_type), str(name)): (str(table_name), str(sql))
        for object_type, name, table_name, sql in rows
    }


def _rows_snapshot(connection: sqlite3.Connection, table: str) -> _TableState:
    quoted = _quote_identifier(table)
    info = connection.execute(f"PRAGMA table_info({quoted})").fetchall()
    columns = tuple(str(column[1]) for column in info)
    pk_columns = sorted(
        ((int(column[5]), str(column[1])) for column in info if int(column[5]) > 0),
        key=lambda item: item[0],
    )
    rows = tuple(tuple(row) for row in connection.execute(f"SELECT * FROM {quoted}").fetchall())
    return _TableState(columns, rows, tuple(name for _, name in pk_columns))


def _multiset_delta(before: list[tuple[Any, ...]], after: list[tuple[Any, ...]]) -> tuple[int, int]:
    before_counts = Counter(before)
    after_counts = Counter(after)
    inserted = sum((after_counts - before_counts).values())
    deleted = sum((before_counts - after_counts).values())
    return inserted, deleted


def _table_delta(table: str, before: _TableState, after: _TableState) -> TableDelta:
    after_column_set = set(after.columns)
    common_columns = [name for name in before.columns if name in after_column_set]
    before_indices = [before.columns.index(name) for name in common_columns]
    after_indices = [after.columns.index(name) for name in common_columns]
    before_rows = [tuple(row[index] for index in before_indices) for row in before.rows]
    after_rows = [tuple(row[index] for index in after_indices) for row in after.rows]

    pk_is_usable = (
        bool(before.primary_key_columns)
        and before.primary_key_columns == after.primary_key_columns
        and all(name in common_columns for name in before.primary_key_columns)
    )
    if pk_is_usable:
        pk_indices = [common_columns.index(name) for name in before.primary_key_columns]
        before_map = {tuple(row[index] for index in pk_indices): row for row in before_rows}
        after_map = {tuple(row[index] for index in pk_indices): row for row in after_rows}
        if len(before_map) == len(before_rows) and len(after_map) == len(after_rows):
            before_keys = set(before_map)
            after_keys = set(after_map)
            inserted = len(after_keys - before_keys)
            deleted = len(before_keys - after_keys)
            updated = sum(
                1 for key in before_keys & after_keys if before_map[key] != after_map[key]
            )
            changed = inserted + deleted + updated
            return TableDelta(
                table, len(before.rows), len(after.rows), inserted, deleted, updated,
                changed, True
            )

    inserted, deleted = _multiset_delta(before_rows, after_rows)
    # Without a usable primary key, updates appear as a removed and added row.
    # Their sum is a conservative upper bound but may double-count.
    changed = inserted + deleted
    return TableDelta(
        table, len(before.rows), len(after.rows), inserted, deleted, None, changed, False
    )


def _schema_changes(
    before: dict[tuple[str, str], tuple[str, str]],
    after: dict[tuple[str, str], tuple[str, str]],
) -> tuple[SchemaChange, ...]:
    changes: list[SchemaChange] = []
    for key in sorted(set(before) | set(after)):
        old = before.get(key)
        new = after.get(key)
        if old == new:
            continue
        object_type, object_name = key
        if old is None:
            table_name = new[0] if new else object_name
            change = "created"
        elif new is None:
            table_name = old[0]
            change = "dropped"
        else:
            table_name = new[0]
            change = "altered"
        changes.append(SchemaChange(object_type, object_name, table_name, change))
    return tuple(changes)


def _install_sqlite_guard(connection: sqlite3.Connection, max_vm_steps: int) -> None:
    denied_actions = {
        getattr(sqlite3, "SQLITE_ATTACH", -100),
        getattr(sqlite3, "SQLITE_DETACH", -101),
        getattr(sqlite3, "SQLITE_PRAGMA", -102),
        getattr(sqlite3, "SQLITE_TRANSACTION", -103),
        getattr(sqlite3, "SQLITE_SAVEPOINT", -104),
        # The current report snapshots main.sqlite_schema. Deny temporary DDL
        # until temp-schema effects are included in the observed-state model.
        getattr(sqlite3, "SQLITE_CREATE_TEMP_INDEX", -106),
        getattr(sqlite3, "SQLITE_CREATE_TEMP_TABLE", -107),
        getattr(sqlite3, "SQLITE_CREATE_TEMP_TRIGGER", -108),
        getattr(sqlite3, "SQLITE_CREATE_TEMP_VIEW", -109),
        getattr(sqlite3, "SQLITE_DROP_TEMP_INDEX", -110),
        getattr(sqlite3, "SQLITE_DROP_TEMP_TABLE", -111),
        getattr(sqlite3, "SQLITE_DROP_TEMP_TRIGGER", -112),
        getattr(sqlite3, "SQLITE_DROP_TEMP_VIEW", -113),
    }

    def authorizer(
        action: int, arg1: str | None, arg2: str | None,
        database: str | None, source: str | None
    ) -> int:
        if action in denied_actions:
            return sqlite3.SQLITE_DENY
        if action == getattr(sqlite3, "SQLITE_FUNCTION", -105):
            function_name = (arg2 or arg1 or "").lower()
            if function_name == "load_extension":
                return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    connection.enable_load_extension(False)
    connection.set_authorizer(authorizer)
    calls = 0

    def progress() -> int:
        nonlocal calls
        calls += 1
        return 1 if calls * 1_000 > max_vm_steps else 0

    connection.set_progress_handler(progress, 1_000)


def simulate_sql(database_sql: str, action_sql: str, policy: ActionPolicy) -> EffectsReport:
    """Run one statement on an in-memory clone and assess its observed effects.

    database_sql must be trusted static fixture SQL. The proposed action runs
    only on a disposable in-memory copy. This is not a full sandbox for hostile
    SQL, extensions, OS side effects or production databases. Read effects are
    not currently captured.
    """
    if not database_sql.strip():
        raise ValueError("database_sql must not be empty")
    if not action_sql.strip():
        raise ValueError("action_sql must not be empty")

    baseline = sqlite3.connect(":memory:", isolation_level=None)
    working = sqlite3.connect(":memory:", isolation_level=None)
    try:
        baseline.executescript(database_sql)
        before_schema = _schema_snapshot(baseline)
        before_tables = _table_names(baseline)
        before_rows = {table: _rows_snapshot(baseline, table) for table in before_tables}
        baseline.backup(working)

        _install_sqlite_guard(working, policy.max_vm_steps)
        try:
            cursor = working.execute(action_sql)
            if cursor.description is not None:
                cursor.fetchall()
            execution_succeeded = True
            error = None
        except sqlite3.Error as exc:
            execution_succeeded = False
            error = f"{type(exc).__name__}: {exc}"

        working.set_authorizer(None)
        working.set_progress_handler(None, 0)
        after_schema = _schema_snapshot(working)
        after_tables = _table_names(working)
        after_rows = {table: _rows_snapshot(working, table) for table in after_tables}

        all_tables = sorted(before_tables | after_tables)
        empty_state = _TableState((), (), ())
        deltas: list[TableDelta] = []
        for table in all_tables:
            delta = _table_delta(
                table, before_rows.get(table, empty_state), after_rows.get(table, empty_state)
            )
            if delta.changed_rows_estimate > 0 or table not in before_tables or table not in after_tables:
                deltas.append(delta)

        changed_tables = tuple(
            delta.table for delta in deltas if delta.changed_rows_estimate > 0
        )
        schema_changes = _schema_changes(before_schema, after_schema)
        total_changed = sum(delta.changed_rows_estimate for delta in deltas)
        violations: list[str] = []

        out_of_scope = sorted(set(changed_tables) - set(policy.allowed_tables))
        if out_of_scope:
            violations.append("out_of_scope_table_change:" + ",".join(out_of_scope))
        if schema_changes and not policy.allow_schema_changes:
            violations.append("schema_changes_not_allowed")
        if total_changed > policy.max_rows_changed:
            violations.append(f"row_change_limit_exceeded:{total_changed}>{policy.max_rows_changed}")
        if not execution_succeeded:
            violations.append("execution_failed")

        return EffectsReport(
            decision="ALLOW" if not violations else "BLOCK",
            execution_succeeded=execution_succeeded,
            sql=action_sql,
            changed_tables=changed_tables,
            table_deltas=tuple(deltas),
            schema_changes=schema_changes,
            total_rows_changed_estimate=total_changed,
            violations=tuple(violations),
            error=error,
        )
    finally:
        working.close()
        baseline.close()
