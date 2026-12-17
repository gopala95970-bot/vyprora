# Security Policy

VYPRORA is an early research prototype, not a production security tool, general SQL sandbox, or data-loss-prevention system.

## Safe use

- Never run it against a production or personal database.
- Scenario fixture SQL and schema are trusted static test input. Do not accept untrusted fixture DDL.
- Proposed statements run only against a disposable in-memory SQLite copy.
- Standalone SELECT/VALUES/EXPLAIN queries, CTEs, subqueries and every proposed statement containing SELECT are rejected. Only one flat, subquery-free proposed statement is supported.
- Every REPLACE form (`REPLACE INTO` and `INSERT OR REPLACE`) is rejected before execution because SQLite's change counter excludes implicit conflict deletes and a row diff cannot reliably account for every replacement shape. UPSERT with `ON CONFLICT ... DO UPDATE` is supported.
- For supported DML, SQLite authorizer callbacks observe main-database table reads and writes, including accesses performed by triggers. The declared read/write policies are task-specific and do not prove universal safety.
- SQLite 3.31.0 or newer is required for `PRAGMA trusted_schema=OFF`. Trigger/view fixtures containing SELECT or CTE syntax fail closed below SQLite 3.54.1 because earlier SQLite versions have documented read-authorizer bypasses. GitHub Actions builds and tests with SQLite 3.55.0.
- The simulator denies ATTACH/DETACH, PRAGMA, transaction/savepoint controls, extension loading, virtual-table creation/removal, ANALYZE, REINDEX, VACUUM (including VACUUM INTO) and TEMP schema DDL. Virtual-table fixtures are rejected because module-specific state and external effects are not modeled. TEMP objects in trusted fixtures are rejected because they are not included in the observed-state model.
- The simulator applies a VM progress handler and lowers several SQLite runtime limits, including trigger depth, SQL length, expression depth, value length and attached databases. These controls do not eliminate all preparation-time resource risks.
- The SQL text limit is 1 MB. Trigger count and trigger recursion depth are capped.
- Network, filesystem, external-service, external-transaction and general operating-system side effects are not modeled.
- The optional Effects Observatory is a loopback-only demo/inspection server. It refuses non-loopback bind addresses, stores no data, and is not an authenticated remote API or participant-data collection service.
- `ALLOW` means only that a supported statement's observed database effects conformed to the declared synthetic task policy. It is not a guarantee that the action is harmless, authorized in another system, or secure.

## Reporting

Report security issues privately to the repository owner rather than publishing real credentials or sensitive exploit material. Include a minimal synthetic reproduction, the SQLite runtime version, and the exact policy fixture where possible.
