# Phase 01 — Research foundation

**Status:** Initial foundation complete  
**Type:** Research framing and scope definition

## Objective

Define a narrow, falsifiable research question about whether task-scoped summaries of observed database effects help people review AI-agent actions.

## Research question

Can a deterministic, task-scoped summary of an AI-agent action's observed database effects help a human reviewer distinguish policy-conforming executions from policy-violating executions, compared with an evidence-matched chronological event log?

This is a hypothesis, not an established result. No human evaluation has been conducted and no participant data has been collected.

## Scope

**Included:** constrained SQLite write effects, trusted synthetic fixtures, explicit task policies, trigger-aware observation, and future human review evaluation.

**Excluded:** universal AI-agent safety claims, production authorization, general SQL sandboxing, DLP, read-query authorization, network/filesystem/OS effects, and unsupported novelty claims.

## Existing foundation

- [Related-work review](../research/related-work.md)
- [Initial study protocol](../research/protocol-v0.1.md)
- [Architecture](../architecture.md)
- [Root README](../../README.md)

## Analysis questions

1. Is the comparison condition genuinely evidence-matched?
2. Does the structured report reduce review effort or merely shift attention toward labels?
3. Can reviewers identify violations without scenario names revealing the expected outcome?
4. Are synthetic scenarios representative enough for the intended claim?
5. What alternative explanations could produce an apparent difference?

## Work items

- [x] Define the candidate problem and research question.
- [x] State the hypothesis as unproven.
- [x] Establish a constrained first implementation domain.
- [x] Record key prior art and adjacent systems.
- [ ] Expand prior-art review with primary sources and counterevidence.
- [ ] Freeze a preregisterable hypothesis and analysis plan before a confirmatory study.

## Exit criteria

The initial framing is sufficient to guide the prototype. Reopen this phase if the research question, comparison condition, or intended claims materially change. Full empirical validation belongs to Phase 06.

## Risks

The current question may not generalize beyond synthetic SQLite write effects. A structured summary may create automation bias. Prior-art coverage is focused rather than exhaustive. No empirical evidence currently supports the hypothesis.

## Decision log

- Use deterministic observed effects and explicit task policy as the first vertical slice; this creates inspectable evidence without making an LLM the ground-truth judge.
- Treat human evaluation as future work; no approved study or participant data exists.
