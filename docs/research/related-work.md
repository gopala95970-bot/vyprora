# Related Work: Effects, Approval and Human Oversight

**Reviewed:** 18 December 2026  
**Status:** Focused initial review, not an exhaustive systematic review.

## Main conclusion

VYPRORA must not claim to invent effect previews, safe twins, reversible staging, consequence-oriented approval, or human oversight measurement. Several current works directly cover these concepts.

A narrower question remains plausible: how do human reviewers use deterministic, task-scoped relational-database effect diffs when identical SQL text has different consequences due to triggers or other database context? This is a candidate question, not an established novelty claim. CCL is the strongest direct human approval-interface prior art in this review; VYPRORA's first candidate study tests a narrower report-organization intervention, not CCL-style intent binding or cumulative artifact lineage. Its effect estimates must not be transferred.

## Comparison

| Work | Date / status | Contribution | Relevance and limits for VYPRORA |
|---|---|---|---|
| [Caper — “Shall We Approve?”](https://arxiv.org/abs/2610.40753) | Submitted 29 Oct 2026; arXiv preprint | Pre-executes shell commands inside a snapshotted task container, uses system-call tracing, and provides a bounded effects report to an independent LLM approver. Evaluates SABER and YoloFS-Ext. | Very close prior art. YoloFS-Ext contains 102 dangerous tasks and 102 safe twins; twin tasks share files, request and command, while the invoked tool code differs. Caper reports 7.8% harmful outcomes and 1.0% false-block rate on safe twins. Its studied approver is an LLM, not a recruited human participant. VYPRORA's SQL trigger cases are a narrow domain adaptation, not a new general effect-preview method. |
| [YoloFS — “Don’t Let AI Agents YOLO Your Files”](https://arxiv.org/abs/2604.13536) | SOSP 2026 paper; peer-reviewed conference publication | Agent-native filesystem with staged mutations, snapshots and progressive permissions. Analyzes 290 public reports; evaluates 11 hidden-side-effect tasks and 112 routine tasks. | Very close effects/staging/control prior art. In the routine-task evaluation, an automated task driver selects “allow” or “don't ask again”; these interaction counts are not equivalent to a randomized study of human comprehension. YoloFS still directly addresses user review, reversibility and filesystem effects. |
| [Cumulative Consent Ledger — “When a Permitted Action Completes a Forbidden Workflow”](https://arxiv.org/abs/2611.28454) | Submitted 21 Nov 2026; arXiv preprint | Consequence-oriented approval interface combining user intent, exact action, cumulative consequence and artifact lineage. Reports a between-subjects study with 80 participants and 960 approval decisions. | Direct counterexample to the broad claim that human consequence-aware approval interfaces have not been studied. Reported unsafe approvals were 24.2% vs 32.5% for an evidence-matched chronological log; the adjusted difference remained uncertain (−7.9 points; 95% CrI −19.7 to 3.8). Its focus is multi-step artifact lineage, not specifically relational SQL row effects and trigger cascades. |
| [From Approval to Abuse](https://arxiv.org/abs/2610.22987) | Submitted 16 Oct 2026; arXiv preprint | Studies adversarial elicitation of over-broad reusable allow-rules in coding-agent harnesses. Reports 58% target-rule elicitation and a downstream semantic blast radius across evaluated capability cases. | Important prior art for persistent permission changes and allow-rule risk. The attack analysis conditional on rule approval is not itself a randomized human study of how people judge proposed rules. Do not claim rule acceptance is wholly unstudied without a deeper review. |
| [Anthropic Claude Code auto-mode evaluation](https://claude.com/resources/articles/auto-mode-default-in-claude-code) | 7 Aug 2026; vendor research/product article, updated 22 Oct 2026 | Reports a controlled study with 1,053 paid testers. Testers caught 143 of 1,053 substituted dangerous prompts (13.6%); the reported human block rate fell from about 17% early to about 5% after 50+ previous prompts. | Directly relevant to manual approval and fatigue, but vendor-run and specific to its test environment and participant population. Treat as Anthropic's reported result, not a universal human catch rate. |
| [Overseeing Agents Without Constant Oversight](https://arxiv.org/abs/2602.16844) | Submitted 18 Feb 2026; arXiv paper | Three user studies of trace designs for a computer-use agent. A redesigned trace reduced error-finding time, but final accuracy did not meaningfully improve. | Shows trace presentation and human verification are already studied. Different environment, but a counterexample to generic human-oversight-interface novelty. |
| [Comparing Human Oversight Strategies for Computer-Use Agents](https://arxiv.org/abs/2604.04918) | Submitted 6 Apr 2026; arXiv paper | Mixed-methods study with 48 participants comparing four oversight strategies in a live web environment. | Further counterevidence to broad human-oversight-gap claims; a different action domain and risk model. |

## Corrections to the initial independent review

1. **Caper already does effects-before-approval.** The paper explicitly presents bounded observed-effects reports and safe twins. VYPRORA cannot claim the general technique as original.
2. **YoloFS does more than file diffs.** It stages filesystem mutations and enables user/agent inspection and reversal. Its routine-task interaction counts use an automated driver and should not be described as a human-participant comprehension experiment.
3. **CCL is a human-study counterexample.** It reports 80 participants and 960 approval decisions. Therefore, the statement that no human evaluation of consequence-oriented approval exists is too broad.
4. **A narrow SQL question may remain.** The initial search did not establish that no study compares human judgments of task-scoped SQL effects under trigger/cascade context. This needs more prior-art search before being presented as a gap.
5. **The allow-rule gap is unresolved.** From Approval to Abuse is close prior art. Do not state that acceptance of proposed persistent rules is unmeasured without examining the full paper and related literature.

## Candidate research direction (not a novelty claim)

> In controlled relational-database tasks where identical SQL text can have different consequences because of triggers or schema state, does a deterministic, task-scoped effects summary help human reviewers distinguish policy-violating from policy-conforming executions compared with an evidence-matched chronological database event log, without increasing false blocks?

The current code implements a deterministic simulator/oracle and a local operator/demo console. It does not implement a participant-study interface or collect human data. The candidate question should be revised after deeper prior-art review and pilot-protocol assessment.

## Primary sources and verification

- Caper: https://arxiv.org/abs/2610.40753
- YoloFS: https://arxiv.org/abs/2604.13536
- Cumulative Consent Ledger: https://arxiv.org/abs/2611.28454
- From Approval to Abuse: https://arxiv.org/abs/2610.22987
- Anthropic auto-mode evaluation: https://claude.com/resources/articles/auto-mode-default-in-claude-code
- Overseeing Agents Without Constant Oversight: https://arxiv.org/abs/2602.16844
- Comparing Human Oversight Strategies for Computer-Use Agents: https://arxiv.org/abs/2604.04918

This is a focused initial comparison, not a systematic review. Preprints and vendor-reported findings are labeled as such. All reported numbers should be rechecked against the paper's full text before inclusion in any publication.


## Adjacent implementation tools (not papers)

The research prior-art discussion should also distinguish practical SQL-governance tools from peer-reviewed research:

- [sql-write-gate](https://pypi.org/project/sql-write-gate/) describes a deterministic policy engine using SQLGlot AST parsing, catalog metadata and policy configuration to classify SQL operations. This is close to VYPRORA's task-scoped policy intent, but its static parse/catalog approach is not the same measurement as executing a statement on a disposable SQLite copy and comparing observed before/after state. Verify the current package version and implementation before making detailed comparative claims.
- [sql-steward](https://pypi.org/project/sql-steward/) describes a governed SQL gateway for agents that compiles typed tools into constrained, read-only SQL and rejects tagged PII before retrieval. Its enforced read-only design and semantic-layer model differ from VYPRORA's proposed write-effect review tasks, but it is relevant to the broader agent/database safety problem.
- [sql-guard](https://github.com/sakura-sky/sql-guard) describes a deterministic, SQLGlot-based policy engine for LLM-generated SQL with multi-dialect support and allow/confirm/deny outcomes. It is another adjacent implementation and should be compared by supported dialects, static policy checks and enforcement point.

These are implementation references, not substitutes for a scholarly related-work search. Their README/PyPI descriptions are vendor or project self-descriptions; independent evaluation and exact feature verification are still needed.
