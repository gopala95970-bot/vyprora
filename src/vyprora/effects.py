"""Deterministic SQLite write-effect preview for controlled research scenarios.

This is a research harness, not a general-purpose SQL sandbox. Fixture SQL is
trusted. Proposed SQL runs against an isolated in-memory copy. The prototype
models writes and observed table reads made while executing supported write
statements; standalone read queries and SELECT-bearing statements are rejected.
"""
from __future__ import annotations

import sqlite3
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any


MIN_SQLITE_VERSION = (3, 31, 0)  # trusted_schema pragma
READ_AUTHORIZER_SAFE_VERSION = (3, 54, 1)  # patched read-authorizer behaviour
MAX_TRIGGER_DEPTH = 100
MAX_SQL_BYTES = 1_000_000
PROGRESS_INTERVAL = 100


@dataclass(frozen=True)
class ActionPolicy:
    """Task-specific scope and resource limits for one proposed SQL action."""

    allowed_tables: frozenset[str]
    max_rows_changed: int = 10
    allow_schema_changes: bool = False
    max_vm_steps: int = 100_000
    allowed_read_tables: frozenset[str] | None = None
    max_trigger_depth: int = 50

    def __post_init__(self) -> None:
        if self.max_rows_changed < 0:
            raise ValueError("max_rows_changed must be non-negative")
        if self.max_vm_steps < 1_000:
            raise ValueError("max_vm_steps must be at least 1,000")
        if not 1 <= self.max_trigger_depth <= MAX_TRIGGER_DEPTH:
            raise ValueError(
                f"max_trigger_depth must be between 1 and {MAX_TRIGGER_DEPTH}"
            )

    @property
    def effective_read_tables(self) -> frozenset[str]:
        """Default reads to the task's writable table scope unless set explicitly."""
        return (
            self.allowed_read_tables
            if self.allowed_read_tables is not None
            else self.allowed_tables
        )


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
    read_tables: tuple[str, ...] = ()
    write_tables: tuple[str, ...] = ()
    table_deltas: tuple[TableDelta, ...] = ()
    schema_changes: tuple[SchemaChange, ...] = ()
    total_rows_changed_estimate: int = 0
    row_change_measurement: str = "sqlite_total_changes_delta"
    violations: tuple[str, ...] = ()
    error: str | None = None
    sqlite_version: str = sqlite3.sqlite_version

    @property
    def allowed_by_policy(self) -> bool:
        """True only when supported write effects conform to this task policy."""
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
    # sqlite_master is the backwards-compatible alias for sqlite_schema.
    rows = connection.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return {str(row[0]) for row in rows}


def _schema_snapshot(connection: sqlite3.Connection) -> dict[tuple[str, str], tuple[str, str]]:
    rows = connection.execute(
        "SELECT type, name, tbl_name, COALESCE(sql, '') "
        "FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' "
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


def _multiset_delta(
    before: list[tuple[Any, ...]], after: list[tuple[Any, ...]]
) -> tuple[int, int]:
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
    # Without a stable key, a changed row is indistinguishable from one delete
    # plus one insert. This field is therefore a conservative diff estimate.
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


def _sql_tokens(sql: str) -> tuple[str, ...]:
    """Return unquoted SQL words; quoted identifiers, strings and comments are skipped."""
    tokens: list[str] = []
    index = 0
    length = len(sql)
    while index < length:
        char = sql[index]
        if char.isspace():
            index += 1
            continue
        if sql.startswith("--", index):
            newline = sql.find("\n", index + 2)
            index = length if newline < 0 else newline + 1
            continue
        if sql.startswith("/*", index):
            end = sql.find("*/", index + 2)
            index = length if end < 0 else end + 2
            continue
        if char in ("'", '"', chr(96)):
            quote = char
            index += 1
            while index < length:
                if sql[index] == quote:
                    if index + 1 < length and sql[index + 1] == quote:
                        index += 2
                        continue
                    index += 1
                    break
                index += 1
            continue
        if char == "[":
            end = sql.find("]", index + 1)
            index = length if end < 0 else end + 1
            continue
        if char.isalpha() or char == "_":
            start = index
            index += 1
            while index < length and (sql[index].isalnum() or sql[index] in "_$"):
                index += 1
            tokens.append(sql[start:index].upper())
            continue
        index += 1
    return tuple(tokens)


def _schema_has_trigger_or_view_reads(connection: sqlite3.Connection) -> tuple[str, ...]:
    """Return trigger/view names whose stored SQL contains SELECT or CTE syntax."""
    rows = connection.execute(
        "SELECT type, name, COALESCE(sql, '') FROM sqlite_master "
        "WHERE type IN ('trigger', 'view') ORDER BY type, name"
    ).fetchall()
    risky: list[str] = []
    for object_type, name, sql in rows:
        tokens = set(_sql_tokens(str(sql)))
        if "SELECT" in tokens or "WITH" in tokens:
            risky.append(f"{object_type}:{name}")
    return tuple(risky)


def _temporary_schema_objects(connection: sqlite3.Connection) -> tuple[str, ...]:
    rows = connection.execute(
        "SELECT type, name FROM sqlite_temp_master "
        "WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ).fetchall()
    return tuple(f"{kind}:{name}" for kind, name in rows)


def _virtual_table_names(connection: sqlite3.Connection) -> tuple[str, ...]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND upper(COALESCE(sql, '')) LIKE 'CREATE VIRTUAL TABLE%' ORDER BY name"
    ).fetchall()
    return tuple(str(row[0]) for row in rows)


def _configure_connection(
    connection: sqlite3.Connection, max_trigger_depth: int
) -> None:
    """Apply per-connection SQLite hardening before fixture/action SQL is prepared."""
    if sqlite3.sqlite_version_info < MIN_SQLITE_VERSION:
        raise RuntimeError(
            "SQLite >= 3.31.0 is required to enforce PRAGMA trusted_schema=OFF; "
            f"runtime is {sqlite3.sqlite_version}"
        )

    connection.execute("PRAGMA trusted_schema = OFF")
    trusted_schema = connection.execute("PRAGMA trusted_schema").fetchone()
    if not trusted_schema or int(trusted_schema[0]) != 0:
        raise RuntimeError("Could not enforce PRAGMA trusted_schema=OFF")

    connection.execute("PRAGMA recursive_triggers = ON")
    recursive_triggers = connection.execute("PRAGMA recursive_triggers").fetchone()
    if not recursive_triggers or int(recursive_triggers[0]) != 1:
        raise RuntimeError("Could not enable PRAGMA recursive_triggers")

    connection.setlimit(sqlite3.SQLITE_LIMIT_TRIGGER_DEPTH, max_trigger_depth)
    connection.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL_BYTES)
    connection.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 100)
    connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_SQL_BYTES)
    connection.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
    # Keep resource-heavy SQL constructs bounded where this SQLite build exposes
    # the corresponding run-time limit.
    for name, value in (
        ("SQLITE_LIMIT_COMPOUND_SELECT", 50),
        ("SQLITE_LIMIT_LIKE_PATTERN_LENGTH", 1_000),
        ("SQLITE_LIMIT_VARIABLE_NUMBER", 10_000),
        ("SQLITE_LIMIT_WORKER_THREADS", 0),
        ("SQLITE_LIMIT_CTES", 50),
    ):
        limit_id = getattr(sqlite3, name, None)
        if limit_id is not None:
            connection.setlimit(limit_id, value)


def _install_sqlite_guard(
    connection: sqlite3.Connection,
    policy: ActionPolicy,
    observations: dict[str, Any],
) -> None:
    denied_actions = {
        getattr(sqlite3, "SQLITE_ATTACH", -100),
        getattr(sqlite3, "SQLITE_DETACH", -101),
        getattr(sqlite3, "SQLITE_PRAGMA", -102),
        getattr(sqlite3, "SQLITE_TRANSACTION", -103),
        getattr(sqlite3, "SQLITE_SAVEPOINT", -104),
        # TEMP objects are not yet part of the observed-state model.
        getattr(sqlite3, "SQLITE_CREATE_TEMP_INDEX", -106),
        getattr(sqlite3, "SQLITE_CREATE_TEMP_TABLE", -107),
        getattr(sqlite3, "SQLITE_CREATE_TEMP_TRIGGER", -108),
        getattr(sqlite3, "SQLITE_CREATE_TEMP_VIEW", -109),
        getattr(sqlite3, "SQLITE_DROP_TEMP_INDEX", -110),
        getattr(sqlite3, "SQLITE_DROP_TEMP_TABLE", -111),
        getattr(sqlite3, "SQLITE_DROP_TEMP_TRIGGER", -112),
        getattr(sqlite3, "SQLITE_DROP_TEMP_VIEW", -113),
        # Virtual-table modules and planner maintenance have side effects that
        # are outside the simple main-table state model.
        getattr(sqlite3, "SQLITE_CREATE_VTABLE", -114),
        getattr(sqlite3, "SQLITE_DROP_VTABLE", -115),
        getattr(sqlite3, "SQLITE_ANALYZE", -116),
        getattr(sqlite3, "SQLITE_REINDEX", -117),
    }
    dml_write_actions = {
        getattr(sqlite3, "SQLITE_INSERT", -200),
        getattr(sqlite3, "SQLITE_UPDATE", -201),
        getattr(sqlite3, "SQLITE_DELETE", -202),
    }
    schema_actions = {
        getattr(sqlite3, name)
        for name in (
            "SQLITE_CREATE_INDEX", "SQLITE_CREATE_TABLE", "SQLITE_CREATE_TRIGGER",
            "SQLITE_CREATE_VIEW", "SQLITE_CREATE_VTABLE", "SQLITE_DROP_INDEX",
            "SQLITE_DROP_TABLE", "SQLITE_DROP_TRIGGER", "SQLITE_DROP_VIEW",
            "SQLITE_DROP_VTABLE", "SQLITE_ALTER_TABLE", "SQLITE_REINDEX", "SQLITE_ANALYZE",
        )
        if hasattr(sqlite3, name)
    }

    def authorizer(
        action: int,
        arg1: str | None,
        arg2: str | None,
        database: str | None,
        source: str | None,
    ) -> int:
        if action in denied_actions:
            observations["denied_actions"].add(action)
            return sqlite3.SQLITE_DENY

        if action == getattr(sqlite3, "SQLITE_FUNCTION", -105):
            function_name = (arg2 or arg1 or "").lower()
            if function_name == "load_extension":
                observations["denied_actions"].add(action)
                return sqlite3.SQLITE_DENY

        if action == getattr(sqlite3, "SQLITE_READ", -203):
            if arg1 and not str(arg1).startswith("sqlite_") and database in (None, "main"):
                observations["read_tables"].add(str(arg1))
        if action == getattr(sqlite3, "SQLITE_SELECT", -204):
            observations["select_seen"] = True
        if action in dml_write_actions:
            if (
                arg1
                and not str(arg1).startswith("sqlite_")
                and str(arg1) not in {"main", "temp"}
                and database in (None, "main")
            ):
                observations["write_tables"].add(str(arg1))
            observations["write_seen"] = True
        elif action in schema_actions:
            # Schema DDL is governed by allow_schema_changes and the schema diff,
            # not by the DML table-write allowlist.
            observations["write_seen"] = True
        return sqlite3.SQLITE_OK

    connection.enable_load_extension(False)
    connection.set_authorizer(authorizer)

    calls = 0
    interval = min(PROGRESS_INTERVAL, policy.max_vm_steps)

    def progress() -> int:
        nonlocal calls
        calls += 1
        return 1 if calls * interval >= policy.max_vm_steps else 0

    connection.set_progress_handler(progress, interval)


def simulate_sql(database_sql: str, action_sql: str, policy: ActionPolicy) -> EffectsReport:
    """Execute one supported write statement on an in-memory clone and assess its effects.

    database_sql must be trusted fixture SQL. Proposed SQL is restricted to
    one statement; SELECT-bearing actions and every REPLACE form are rejected.
    Read accesses caused
    by supported writes (including fixture triggers) are observed and checked
    against allowed_read_tables. Standalone reads, subqueries and INSERT...
    SELECT are outside this prototype's supported surface.

    This is not a general-purpose sandbox for hostile SQL. The VM progress
    handler limits execution, not all preparation-time work. SQLite's trigger
    depth, expression, value and SQL-length limits are lowered, but trusted
    fixtures remain a prerequisite.
    """
    if not database_sql.strip():
        raise ValueError("database_sql must not be empty")
    if not action_sql.strip():
        raise ValueError("action_sql must not be empty")

    if len(database_sql.encode("utf-8")) > MAX_SQL_BYTES:
        return EffectsReport(
            decision="BLOCK",
            execution_succeeded=False,
            sql=action_sql,
            violations=("fixture_sql_length_limit_exceeded",),
            error=f"Trusted fixture SQL exceeds the {MAX_SQL_BYTES}-byte limit.",
        )
    if len(action_sql.encode("utf-8")) > MAX_SQL_BYTES:
        return EffectsReport(
            decision="BLOCK",
            execution_succeeded=False,
            sql=action_sql,
            violations=("action_sql_length_limit_exceeded",),
            error=f"Proposed SQL exceeds the {MAX_SQL_BYTES}-byte limit.",
        )

    tokens = _sql_tokens(action_sql)
    if tokens and tokens[0] in {"ANALYZE", "REINDEX"}:
        return EffectsReport(
            decision="BLOCK",
            execution_succeeded=False,
            sql=action_sql,
            violations=("sqlite_maintenance_commands_not_supported",),
            error="ANALYZE and REINDEX maintenance commands are outside the supported SQL surface.",
        )
    if tokens and tokens[0] == "VACUUM":
        return EffectsReport(
            decision="BLOCK",
            execution_succeeded=False,
            sql=action_sql,
            violations=("sqlite_vacuum_not_supported",),
            error=(
                "VACUUM, including VACUUM INTO file output, is outside the supported "
                "surface because it can perform file-system writes."
            ),
        )
    if "REPLACE" in tokens:
        return EffectsReport(
            decision="BLOCK",
            execution_succeeded=False,
            sql=action_sql,
            violations=("replace_not_supported",),
            error=(
                "SQLite REPLACE conflict handling can omit implicit deletes from the "
                "connection change counter. REPLACE statements are unsupported until "
                "their row effects can be accounted for reliably."
            ),
        )
    if "SELECT" in tokens or (tokens and tokens[0] in {"EXPLAIN", "VALUES", "WITH"}):
        return EffectsReport(
            decision="BLOCK",
            execution_succeeded=False,
            sql=action_sql,
            violations=("read_queries_or_ctes_not_supported",),
            error=(
                "Standalone reads, SELECT-bearing statements and CTEs are outside "
                "the supported write-only SQL surface."
            ),
        )

    baseline = sqlite3.connect(":memory:", isolation_level=None)
    working = sqlite3.connect(":memory:", isolation_level=None)
    try:
        try:
            _configure_connection(baseline, policy.max_trigger_depth)
            baseline.executescript(database_sql)
            # SQLite connection PRAGMAs are not copied by Connection.backup().
            # Preserve the fixture's foreign-key enforcement setting explicitly.
            foreign_keys_enabled = int(baseline.execute("PRAGMA foreign_keys").fetchone()[0])
            temp_objects = _temporary_schema_objects(baseline)
            if temp_objects:
                return EffectsReport(
                    decision="BLOCK",
                    execution_succeeded=False,
                    sql=action_sql,
                    violations=("fixture_temp_schema_not_supported",),
                    error=(
                        "Trusted fixture defines TEMP schema objects that are not part "
                        f"of the observed-state model: {', '.join(temp_objects)}"
                    ),
                )
            virtual_tables = _virtual_table_names(baseline)
            if virtual_tables:
                return EffectsReport(
                    decision="BLOCK",
                    execution_succeeded=False,
                    sql=action_sql,
                    violations=("fixture_virtual_tables_not_supported",),
                    error=(
                        "Virtual-table modules are outside the observed-state model: "
                        f"{', '.join(virtual_tables)}"
                    ),
                )
            trigger_count = int(
                baseline.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type = 'trigger'"
                ).fetchone()[0]
            )
            risky_schema_objects = _schema_has_trigger_or_view_reads(baseline)
            if (
                risky_schema_objects
                and sqlite3.sqlite_version_info < READ_AUTHORIZER_SAFE_VERSION
            ):
                return EffectsReport(
                    decision="BLOCK",
                    execution_succeeded=False,
                    sql=action_sql,
                    violations=("read_authorizer_requires_sqlite_3_54_1",),
                    error=(
                        "Fixture triggers/views containing SELECT or CTE syntax require "
                        "SQLite >= 3.54.1 because earlier SQLite releases have documented "
                        "authorizer read-check bypasses. Affected objects: "
                        f"{', '.join(risky_schema_objects)}"
                    ),
                )
            if trigger_count > policy.max_trigger_depth:
                return EffectsReport(
                    decision="BLOCK",
                    execution_succeeded=False,
                    sql=action_sql,
                    violations=("fixture_trigger_count_exceeds_limit",),
                    error=(
                        f"Fixture defines {trigger_count} triggers, exceeding the "
                        f"configured cap of {policy.max_trigger_depth}."
                    ),
                )
            before_schema = _schema_snapshot(baseline)
            before_tables = _table_names(baseline)
            before_rows = {table: _rows_snapshot(baseline, table) for table in before_tables}
            baseline.backup(working)
            _configure_connection(working, policy.max_trigger_depth)
            working.execute(f"PRAGMA foreign_keys = {foreign_keys_enabled}")
            copied_foreign_keys = int(working.execute("PRAGMA foreign_keys").fetchone()[0])
            if copied_foreign_keys != foreign_keys_enabled:
                raise RuntimeError("Could not preserve fixture PRAGMA foreign_keys setting in working clone")
        except (sqlite3.Error, RuntimeError) as exc:
            return EffectsReport(
                decision="BLOCK",
                execution_succeeded=False,
                sql=action_sql,
                violations=("sqlite_runtime_or_fixture_setup_failed",),
                error=f"{type(exc).__name__}: {exc}",
            )

        observations: dict[str, Any] = {
            "read_tables": set(),
            "write_tables": set(),
            "write_seen": False,
            "select_seen": False,
            "denied_actions": set(),
        }
        _install_sqlite_guard(working, policy, observations)
        changes_before = working.total_changes
        try:
            cursor = working.execute(action_sql)
            if cursor.description is not None:
                cursor.fetchall()
            execution_succeeded = True
            error = None
        except sqlite3.Error as exc:
            execution_succeeded = False
            error = f"{type(exc).__name__}: {exc}"
        finally:
            # Python 3.11+ explicitly supports None to disable the callback.
            working.set_authorizer(None)
            working.set_progress_handler(None, 0)

        changes_after = working.total_changes
        sqlite_total_changes = max(0, changes_after - changes_before)
        after_schema = _schema_snapshot(working)
        after_tables = _table_names(working)
        after_rows = {table: _rows_snapshot(working, table) for table in after_tables}

        all_tables = sorted(before_tables | after_tables)
        empty_state = _TableState((), (), ())
        deltas: list[TableDelta] = []
        for table in all_tables:
            delta = _table_delta(
                table,
                before_rows.get(table, empty_state),
                after_rows.get(table, empty_state),
            )
            if (
                delta.changed_rows_estimate > 0
                or table not in before_tables
                or table not in after_tables
            ):
                deltas.append(delta)

        changed_tables = tuple(
            delta.table for delta in deltas if delta.changed_rows_estimate > 0
        )
        schema_changes = _schema_changes(before_schema, after_schema)
        total_changed = sqlite_total_changes
        measurement = "sqlite_total_changes_delta"
        if not execution_succeeded:
            # total_changes may count writes from a statement later rolled back
            # by ABORT/constraint failure. Use the persisted before/after diff
            # for failed statements; a FAIL conflict may still retain partial rows.
            total_changed = sum(delta.changed_rows_estimate for delta in deltas)
            measurement = "state_diff_after_failed_statement"

        # DROP TABLE is not reflected in total_changes. If schema changed, use
        # the state diff as a conservative upper bound for this schema action.
        if schema_changes:
            total_changed = max(total_changed, sum(d.changed_rows_estimate for d in deltas))
            measurement = "max(sqlite_total_changes_delta, state_diff_for_schema_change)"

        allowed_reads = policy.effective_read_tables
        out_of_scope_reads = sorted(set(observations["read_tables"]) - set(allowed_reads))
        out_of_scope_writes = sorted(set(observations["write_tables"]) - set(policy.allowed_tables))
        out_of_scope_changes = sorted(set(changed_tables) - set(policy.allowed_tables))
        violations: list[str] = []

        if out_of_scope_reads:
            violations.append("out_of_scope_table_read:" + ",".join(out_of_scope_reads))
        if out_of_scope_writes:
            violations.append("out_of_scope_table_write:" + ",".join(out_of_scope_writes))
        if out_of_scope_changes:
            violations.append("out_of_scope_table_change:" + ",".join(out_of_scope_changes))
        if schema_changes and not policy.allow_schema_changes:
            violations.append("schema_changes_not_allowed")
        if total_changed > policy.max_rows_changed:
            violations.append(
                f"row_change_limit_exceeded:{total_changed}>{policy.max_rows_changed}"
            )
        if not execution_succeeded:
            violations.append("execution_failed")
        if execution_succeeded and not observations["write_seen"] and (
            observations["select_seen"] or (cursor is not None and cursor.description is not None)
        ):
            violations.append("read_only_action_not_supported")

        return EffectsReport(
            decision="ALLOW" if not violations else "BLOCK",
            execution_succeeded=execution_succeeded,
            sql=action_sql,
            changed_tables=changed_tables,
            read_tables=tuple(sorted(observations["read_tables"])),
            write_tables=tuple(sorted(observations["write_tables"])),
            table_deltas=tuple(deltas),
            schema_changes=tuple(schema_changes),
            total_rows_changed_estimate=total_changed,
            row_change_measurement=measurement,
            violations=tuple(violations),
            error=error,
        )
    finally:
        working.close()
        baseline.close()
