# Changelog

All notable changes to VYPRORA are documented here.

## [0.2.0] — 2026-12-18

### Added
- Loopback-only Effects Observatory browser interface served by the Python standard library.
- Local JSON API for health, trusted fixture discovery, one-off evaluation and matched-context comparison.
- Side-by-side execution of byte-identical SQL against matched safe/violating trigger fixtures.
- Strict same-origin CSP with separately packaged, allowlisted JavaScript and CSS; paired responses use neutral Context A/Context B labels.
- Architecture, operator, roadmap and research documentation for the local MVP.
- Windows compatibility CI, pinned SQLite runtime identity checks, FTS5 verification and wheel-content verification.
- CLI `--version` output and additional CLI/API regression tests.

### Changed
- Fail closed for every proposed REPLACE form because implicit conflict deletes cannot be reliably accounted for across supported row shapes.
- Explicitly document flat, subquery-free SQL as the supported action surface.
- Match trigger presence/name/shape across the anchor pair to reduce a schema-complexity confound.
- Updated package version to 0.2.0.

### Research boundary
VYPRORA remains a controlled research prototype. The local console is not a participant-study system, hosted service, production authorization layer or hostile-SQL sandbox. No human-subject data has been collected.
