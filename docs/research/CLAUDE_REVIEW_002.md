# Claude Re-Review 002 — VYPRORA SQLite Effects Prototype

**Review target:** Draft PR #3  
**PR:** https://github.com/gopala95970-bot/vyprora/pull/3  
**Branch:** feat/sqlite-effects-prototype  
**Current branch head at preparation:** b57ec62713096e4b2ac01f9b23c9dd6588a70008

## Task

Perform an independent, read-only engineering and research review of the implementation in PR #3. Review the branch diff against main, not only the default-branch README. Inspect the actual files and tests.

## Focus areas

1. **Correctness of the SQLite effects oracle**
   - Before/after snapshots and table row diff logic.
   - Primary-key and no-primary-key handling.
   - Trigger side effects and table scope.
   - Schema changes, including temporary schema operations.
   - SQLite authorizer controls and VM instruction limit.
   - Invalid SQL, multi-statement SQL and failure handling.
   - Any false ALLOW or false BLOCK cases you can demonstrate from the code.

2. **Security boundary**
   - Whether the in-memory clone and authorizer are described accurately.
   - Hidden side effects the current prototype cannot observe.
   - Whether the documentation overstates safety or completeness.
   - Concrete additional tests needed before treating this as more than a controlled test harness.

3. **Tests and reproducibility**
   - Coverage gaps and tests with weak assertions.
   - Packaging, supported Python versions, CLI and GitHub Actions workflow.
   - Whether the test suite meaningfully verifies the research claims.

4. **Research validity and prior art**
   - Check the related-work discussion of Caper, YoloFS, Cumulative Consent Ledger, From Approval to Abuse, and human-oversight studies.
   - Identify missing close prior art or inaccurate characterizations.
   - Distinguish peer-reviewed work, preprints, vendor reports and press coverage.
   - Challenge whether the proposed SQL-specific human study question is sufficiently distinct.
   - Check the sample-size statement: the 30% vs 55% two-independent-proportion approximation gives about 60 independent observations per group at two-sided alpha 0.05 and 80% power; do not translate that into a participant count without accounting for repeated decisions and clustering.

## Required report

Return:
- Executive verdict: approve / approve with changes / do not approve.
- Repository reality check.
- Findings by severity: critical, high, medium, low.
- For each finding: exact file/path and line, why it matters, reproducible example or evidence, and a concrete fix.
- Missing tests, prioritized.
- Prior-art corrections or missing references.
- Whether the current research question should be narrowed, changed or abandoned.
- What evidence would change your recommendation.

## Rules

- Read-only. Do not edit files, commit, merge, deploy or change cloud resources.
- Do not claim novelty.
- Do not invent sources, line numbers, test results or capabilities.
- Cite primary sources and publication/status dates.
- Clearly label verified facts, interpretation and uncertainty.
- Treat the project as an early research prototype, not a production security product.
