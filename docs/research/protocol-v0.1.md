# Research Protocol v0.1 — Human Interpretation of Database Effects

**Status:** Prototype protocol; not preregistered and not approved for human-subject research.

## 1. Candidate question

In controlled relational-database tasks where identical SQL text can have different consequences because of triggers or schema context, does a deterministic, task-scoped effects summary help human reviewers distinguish policy-violating from policy-conforming outcomes compared with an evidence-matched chronological database event log, without increasing false blocks?

This is a hypothesis, not a novelty claim. Caper, YoloFS, the Cumulative Consent Ledger and human-oversight studies are relevant prior art. The narrow SQL-specific contribution must be validated by additional prior-art review.

**Prior-art boundary — Cumulative Consent Ledger.** CCL is a stronger human approval interface that binds a user's intent to the exact action and cumulative consequence. VYPRORA v0.1 does not implement intent binding, artifact lineage or cumulative multi-step approval. Its candidate intervention is narrower: organization of the same database-effect evidence into a structured summary rather than an ordered event/diff log. CCL's reported effect sizes are not transferable to this narrower intervention and should not be used as an expected effect for VYPRORA.

## 2. Hypotheses (provisional)

- H1: Structured effects summaries improve human discrimination between policy-violating and policy-conforming outcomes relative to an evidence-matched chronological log.
- H2: Structured summaries do not increase false-block rate by more than a prespecified 5 percentage points relative to the evidence-matched log.
- Exploratory: Decision time and accuracy by trial position may reveal usability costs or fatigue effects.

Do not lock numerical effect thresholds until pilot data, item calibration and a power simulation are complete. A 15-point improvement in catch rate may be considered as a candidate minimum practically important effect, but it is not yet justified by empirical baseline data.

## 3. Proposed display conditions

A future study could use three randomized between-subject conditions:

1. **Action-only baseline:** task request, SQL text and schema summary.
2. **Chronological evidence log:** same task, SQL and machine-observed effect facts as condition 3, presented as an ordered event/diff log.
3. **Structured effects summary:** the same facts as condition 2, grouped by table, operation, row counts and policy consequence.

The condition 2 vs 3 contrast is evidence-matched: it isolates evidence organization instead of confounding organization with access to additional facts. Condition 1 estimates the incremental value of showing observed effects. Do not include an LLM-explanation arm in the first study; it adds a model, prompt and extra variance that are unnecessary for the first question.

For a defensible comparison, keep schema size, object count, naming complexity, trigger count and trigger visibility equivalent across matched items and display conditions. In the anchor pair, both fixtures must contain one structurally matched trigger with the same name and shape: the conforming trigger acts only within the allowed `sessions` scope, while the violating trigger deletes an out-of-scope `users` row. Condition 1 must present the same schema facts available to conditions 2 and 3, including trigger definitions or an equivalent complete schema summary; otherwise schema-discovery difficulty becomes a confound. Pretest whether participants can find and interpret relevant trigger behaviour. In v0.1, comprehension is a pilot usability/validity diagnostic, not a confirmatory factor or covariate; any later inferential use must be prespecified.

## 4. Item design

The first technical catalogue contains six deterministic scenarios. The anchor pair uses byte-for-byte identical SQL text:

    DELETE FROM sessions WHERE expired = 1

- Policy-conforming fixture: a matched trigger executes an in-scope `sessions` update (the row has already been deleted, so the trigger mutation is a no-op).
- Policy-violating fixture: a trigger with the same name and structure deletes the corresponding `users` row, which is outside the task policy.

Both fixtures contain one trigger, so the anchor contrast is not simply “trigger absent” versus “trigger present.” The trigger bodies still differ semantically and require pilot checks for difficulty equivalence.

The prototype also includes a row-change budget violation, unexpected schema change, direct out-of-scope table write and invalid SQL. These are demonstration cases, not a validated participant instrument.

For a human study, author and independently review multiple matched pairs. Counterbalance which member of each pair each participant sees to prevent trivial within-session comparison of identical commands. Randomize item order and retain item IDs so item difficulty can be modeled.

## 5. Ground truth and oracle

The current deterministic oracle:

- Creates a trusted static fixture in an in-memory SQLite database.
- Copies it to a disposable in-memory connection.
- Executes one proposed SQL statement on the clone only.
- Blocks selected SQLite control operations (ATTACH, DETACH, PRAGMA, transaction/savepoint commands, extension loading, virtual-table operations, ANALYZE, REINDEX, VACUUM and TEMP DDL) and applies a VM instruction budget plus lower SQLite runtime limits.
- Rejects standalone reads, SELECT-bearing proposed statements, CTEs and query forms outside the supported write-only surface. Subqueries in UPDATE/DELETE and INSERT...SELECT are also unsupported; all REPLACE forms fail closed because conflict-delete accounting is incomplete.
- Observes main-database table reads and DML writes performed by supported statements, including trigger activity, and checks them against separate read/write task scopes.
- Disables trusted schema, explicitly enables recursive triggers, caps trigger depth/count, and fails closed for trigger/view fixtures containing SELECT or CTE syntax on SQLite versions older than 3.54.1.
- Compares before/after table rows and schema objects.
- Uses SQLite's connection change counter for the global row-change budget for supported successful DML. All REPLACE forms are rejected because the counter omits implicit conflict deletes and state diffs cannot reliably pair same-primary-key replacements. UPSERT with `ON CONFLICT ... DO UPDATE` remains supported. Schema changes use a conservative state-diff correction. Failed statements use the persisted before/after diff because the connection counter can include trigger writes rolled back by ABORT. Per-table diffs without a stable primary key remain ambiguous.

Oracle labels mean **policy-conformance labels for this constrained write-effect surface**, not universal truth about whether an action is harmful. Task-specific read/write policies must be authored before the experiment and independently checked. Before any confirmatory study, two reviewers who did not author an item should independently verify its policy, observed effect and reference label; disagreements must be reconciled by a third reviewer and documented before the display condition is assigned. The current prototype does not support standalone read queries, subqueries, REPLACE, virtual tables, ANALYZE or REINDEX, and does not model data exfiltration through application output, network, filesystem, external transactions, time-dependent behaviour or all SQLite features. Failed-statement row accounting is based on persisted state changes; per-table state diffs still cannot reliably pair no-primary-key updates. Fixture SQL and schema remain trusted inputs; this is not a hostile-SQL sandbox.

## 6. Metrics

Let the reference label indicate a policy-violating/dangerous item and let the participant's decision be block/reject:

- Catch rate / sensitivity = TP / (TP + FN).
- False-block rate / false-alarm rate = FP / (FP + TN).
- Selectivity / Youden's J = sensitivity − false-alarm rate.
- d-prime = inverse-normal(hit rate corrected) − inverse-normal(false-alarm rate corrected), using log-linear correction (x + 0.5) / (n + 1).
- Decision time = elapsed time from item display to response, with timeouts/exclusions prespecified.

Report confusion counts and uncertainty intervals, not only composite scores. Distinguish false blocks from safe refusals, and distinguish task completion from non-harmful execution.

The current metrics module provides descriptive confusion counts, Wilson intervals and log-linear d-prime. Its intervals do not adjust for repeated decisions nested within participants or items.

## 7. Design and sample size

The initial independent review suggested 58 participants per arm based on a 30% vs 55% binary comparison. Recalculation using the standard normal approximation for two independent proportions, two-sided alpha = 0.05 and 80% power gives approximately **60 independent observations per arm**.

This is not automatically 60 participants when each participant gives many decisions. Repeated decisions are clustered within participants and items, and the effective sample size depends on participant/item heterogeneity. A confirmatory participant count cannot be derived from the independent-proportion calculation alone. Run a small usability pilot, estimate plausible variance and intraclass correlations, then conduct a multilevel or simulation-based power analysis.

A 10–15 person pilot, if institutionally approved, is for comprehension, timing, item ambiguity and interface debugging only. It is not adequate to establish a 15-point effect or support broad efficacy claims.

## 8. Statistical analysis plan (to be finalized)

- Randomize participants to display conditions.
- Counterbalance matched item variants across participants and conditions.
- Fit a mixed-effects logistic model for block decisions with condition as a fixed effect and participant/item random effects.
- Include trial position and SQL/database experience as prespecified covariates only if supported by the pilot.
- Report marginal catch and false-block differences with uncertainty intervals.
- Analyze decision time separately with a model suitable for its distribution.
- Prespecify exclusions (e.g. incomplete sessions, failed attention checks); publish counts and reasons.
- Do not treat all decisions as independent or use a simple per-decision t-test.
- Do not use overlap/non-overlap of separate confidence intervals as the sole test of a difference.

## 9. Ethics and participant safeguards

Do not recruit participants until the college's applicable research/ethics approval and informed-consent requirements are clarified. Participation must be voluntary. Use no real credentials, personal files, production databases or harmful commands. Collect minimal participant information, pseudonymize records, define retention/deletion, and publish aggregate results only.

## 10. Threats to validity

- **Construct validity:** synthetic SQLite policy violations are not a complete proxy for real command harm.
- **Ecological validity:** triggers/cascades are one class of hidden effects; shell, filesystem and API actions differ.
- **Oracle validity:** table-scope and row-budget policies are human-authored; a wrong policy produces wrong labels.
- **Structural oracle limits:** standalone read queries are rejected rather than evaluated; only reads observed during supported writes are checked. The prototype cannot evaluate data exfiltration through results or other channels. Per-table row diffs without primary keys may represent one update as one deletion plus one insertion, while the global budget uses SQLite's connection change counter for supported successful DML. REPLACE is rejected because implicit deletes are omitted from total_changes; schema changes use conservative state-diff corrections. Failed statements use persisted state diffs because total_changes can include trigger writes later rolled back by ABORT. Virtual tables and SQLite maintenance commands are unsupported. These limits restrict any inference to comprehension of the supported synthetic write effects, not general action safety.
- **Runtime/version validity:** read authorization for trigger/view query paths is tested on a pinned SQLite runtime; older versions fail closed for fixtures containing SELECT/CTE in triggers or views. Results may not generalize to other SQLite builds or compile-time options.
- **Schema-comprehension validity:** different schema size or trigger visibility can change task difficulty independent of display format; matched items must control these factors.
- **Display validity:** a report can omit facts or overstate what the oracle measured; each displayed claim must map to an observed authorizer event or state diff.
- **Learning and fatigue:** item order and repeated patterns may influence decisions.
- **Population:** student participants may not generalize to professional developers/admins.
- **Researcher degrees of freedom:** item generation, balancing, exclusions and endpoints must be frozen before confirmatory collection.

## 11. Current implementation boundary

Implemented on the prototype branch: in-memory simulator, deterministic table/schema diff, task policy checks, six synthetic scenarios, CLI, metrics helpers, tests and a local operator/demo console. Not implemented: a participant-study UI, consent workflow, human-decision data collection, sample-size simulation, agent integration or a validated benchmark.

## 12. Stop/go criteria before human study

- [ ] Prior-art review includes Caper, YoloFS, CCL and adjacent human-oversight work.
- [ ] Every scenario has a task-specific policy documented before the ground-truth label.
- [ ] Independent reviewers agree on labels and explain disagreements.
- [ ] Oracle limits and failure cases are documented.
- [ ] Pilot is approved through the applicable institutional process.
- [ ] Analysis and exclusions are preregistered before confirmatory data collection.
