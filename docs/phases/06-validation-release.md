# Phase 06 — Human validation and research release

**Status:** Not started  
**Type:** Human-subject research preparation, analysis, and release

## Objective

Determine—using an appropriately reviewed study—whether the VYPRORA effects-summary presentation improves human review performance or experience compared with an evidence-matched chronological log.

## Entry conditions

Do not recruit participants or collect human-subject data until:
- The study protocol is sufficiently specified.
- Applicable institutional/ethics review and approval are obtained.
- Informed-consent and privacy materials are approved.
- Data minimization, retention, access, and deletion procedures are documented.
- Software and scenarios are frozen and versioned.
- The analysis plan and exclusion rules are documented before outcome inspection.

## Study design questions

- What participant population and eligibility criteria are appropriate?
- What is the primary outcome: decision accuracy, review time, confidence calibration, or another predeclared measure?
- How will the structured report and chronological-log conditions be evidence-matched?
- How will scenario and condition order be randomized or counterbalanced?
- How will policy-conforming and policy-violating cases be balanced?
- How will participant and item clustering be modeled?
- What sample size is justified by power or precision analysis?
- How will missing data, exclusions, and multiple comparisons be handled?

These are open design questions, not settled protocol decisions.

## Planned work

- [ ] Revise protocol v0.1 into a complete study protocol.
- [ ] Obtain applicable ethics/institutional review and approval.
- [ ] Prepare participant information, consent, and privacy materials.
- [ ] Implement a blinded study interface only after protocol approval.
- [ ] Pilot the procedure after approval and document pilot changes.
- [ ] Freeze scenarios, software commit, and analysis plan.
- [ ] Conduct the approved study.
- [ ] Analyze results using the predeclared plan.
- [ ] Report null, negative, and positive findings with uncertainty and limitations.
- [ ] Prepare a reproducible research artifact and release notes.
- [ ] Publish only claims supported by collected evidence.

## Release gates

A public research release should include versioned source and build instructions, exact supported scope and limitations, scenario and protocol provenance, software citation metadata, security guidance, research results with analysis code, and a clear distinction between engineering verification and empirical validation.

## Non-goals

Passing software tests does not validate the human-oversight hypothesis. The current operator console must not collect participant data. Never publish identifiable or sensitive participant information.
