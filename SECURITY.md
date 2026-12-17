# Security Policy

VYPRORA is an early research prototype, not a production security tool.

- Never run it against a production or personal database.
- Scenario fixture SQL must be trusted static test input.
- Proposed SQL is executed only on a disposable in-memory SQLite copy.
- The prototype blocks several SQLite control operations and applies an instruction budget, but it is not a complete sandbox for hostile inputs or operating-system side effects.
- Do not add network access, extension loading, file-backed database access, secrets, or credentials to scenarios.
- Report security issues privately to the repository owner rather than publishing real credentials or sensitive exploit material.
