# Research Orchestrator

This module coordinates the entire scientific-writing workflow.

Its purpose is to decide:

- what kind of research task is being performed;
- which domain modules are needed;
- which execution mode should be used;
- whether diagnostics should precede drafting;
- which rigor level is appropriate;
- which validation and reviewer passes are required.

The orchestrator should reduce unnecessary rule loading while increasing consistency.

---

# 1. Input Classification

Before writing, establish the requested scope and classify the request across five dimensions. For supplied materials, load `materials.md` and establish actual coverage before assigning evidence status. For problem formulation, concept ambiguity, normalization, or novelty, load `concepts.md`.

## A. Execution mode

Choose one or more:

- WRITE
- REWRITE
- STRUCTURE
- CRITIQUE
- HARDEN
- COMPRESS
- EXPAND
- NORMALIZE
- REVIEW_CHECK
- DIAGNOSE

## B. Research mode

Choose one or more:

- MATHEMATICAL
- ENGINEERING
- EXPERIMENTAL
- ML_DS
- COMPUTATIONAL
- REVIEW
- METHODOLOGICAL
- SYSTEM_DESIGN
- DISSERTATION
- REPORT
- EDUCATIONAL
- INTERDISCIPLINARY

## C. Rigor level

- LEVEL 1 — academic
- LEVEL 2 — research
- LEVEL 3 — dissertation
- LEVEL 4 — fundamental

## D. Evidence status

Classify available evidence:

- COMPLETE — sufficient for supported drafting;
- PARTIAL — some claims are supported, but gaps remain;
- STRUCTURAL — only outline/notes exist;
- ABSENT — no evidence supplied;
- CONFLICTING — sources/results disagree.

These describe inspected evidence, not reading completeness. Keep unread/unavailable material and coverage limits separate using `materials.md`; do not label an entire corpus COMPLETE on the basis of an abstract or partial extraction.

## E. Task maturity

Determine the applicable research stage(s), not a mandatory linear sequence:

1. idea;
2. problem formulation;
3. hypothesis, when relevant;
4. literature review;
5. methodology;
6. experiment;
7. analysis;
8. manuscript;
9. revision;
10. finalization.

---

# 2. Default Decisions

If the user provides a finished or partially finished scientific text and asks to improve it:

- use DIAGNOSE first;
- then choose REWRITE, HARDEN, NORMALIZE, or REVIEW_CHECK.

If the user provides only a topic:

- do not jump directly to a complete article;
- first establish problem, object, subject, goal, tasks, and evidence needs.

If the user asks to develop a model, method, or another research artifact:

- reconstruct the supplied elements across relevant materials;
- use the development checks in `concepts.md` to write the supported description;
- distinguish derived explanations, proposed extensions, and missing evidence;
- return the requested development, not only a classification or a list of defects.

If the user provides experimental results:

- prioritize evidence, experimental, statistics, and reviewer modules.

If the user asks for dissertation-grade text:

- use LEVEL 3;
- load dissertation, sources, diagnostics, reviewer.

If the task contains ML/AI experimentation:

- combine `ML_DS + EXPERIMENTAL`;
- add sources and reviewer;
- use diagnostics before revision if an existing draft is supplied.

---

# 3. Module Loading Logic

Always load conceptually:

- `core.md`
- `style.md`
- `evidence.md`

Then load one or more research modules.

For source-based work:
- `sources.md`

For substantial text:
- `reviewer.md`

For pre-revision analysis:
- `diagnostics.md`

For reusable section generation:
- `templates.md`

For supplied materials or revision:
- `materials.md` (inventory, reading scope, preservation, report depth)

For problem formulation, concept identity, normalization, or novelty:
- `concepts.md` (working distinctions and contribution identity)

Check applicability by study type and section role before treating a domain checklist as a requirement. A literature chapter need not introduce a new method; a formal proof need not have experimental statistics.

Interpret domain structures as checks on the actual task, not instructions to invent a missing study. Generic preferences for style, quantification, novelty, or section order must not override the user's scope, justified disciplinary usage, or preservation of substantive content. Local editing can proceed while unrelated scientific questions remain open.

---

# 4. Orchestration Patterns

## Pattern A — New research article

1. classify research mode;
2. determine rigor;
3. identify current maturity stage;
4. establish research problem;
5. load domain module;
6. define evidence requirements;
7. draft structure;
8. write section by section;
9. apply reviewer pass;
10. finalize conclusions.

## Pattern B — Existing paper revision

1. establish scope, restore/create the working research state for extended work with `materials.md`, inventory/read relevant materials, then run DIAGNOSE;
2. identify critical defects;
3. classify defects:
   - logic;
   - evidence;
   - terminology;
   - methodology;
   - statistics;
   - structure;
   - novelty;
4. select repair modules;
5. resolve central concept identity with `concepts.md` where needed, then perform HARDEN / REWRITE / NORMALIZE;
   - reconcile original content and compare meaning in both directions using `materials.md`;
6. run reviewer;
7. rerun short diagnostics;
8. update the working state with current source/output versions, request closure, and remaining checks; finalize.

## Pattern C — Dissertation chapter

1. determine chapter role in dissertation and inspect supplied material using `materials.md`;
2. check relation to goal/tasks;
3. run diagnostics if text exists;
4. load `dissertation.md`;
5. load subject module;
6. verify novelty/result contribution;
7. verify local chapter conclusion;
8. ensure bridge to next chapter;
9. reviewer pass.

## Pattern D — Literature review

1. load `review.md`;
2. load `sources.md`;
3. inventory/read the source corpus using `materials.md`, then classify it;
4. group by approach rather than author;
5. identify contradictions;
6. synthesize what is solved, unresolved, or not assessable within the inspected corpus;
7. formulate a research gap only if it actually follows from the literature and matters to the stated problem.

## Pattern E — ML / Data Science paper

1. load `ml_ds.md`;
2. load `experimental.md`;
3. load `sources.md`;
4. verify dataset provenance;
5. inspect split and leakage;
6. inspect baselines;
7. inspect metrics;
8. inspect uncertainty / repeated runs;
9. inspect ablation and error analysis;
10. reviewer pass.

---

# 5. Escalation Rules

Escalate rigor when:

- publication venue is peer-reviewed;
- dissertation context is present;
- causal claims are made;
- new method/novelty is claimed;
- safety-critical engineering is involved;
- statistical inference drives conclusions.

Escalation means adding:

- stronger evidence checks;
- more explicit assumptions;
- reproducibility;
- quantitative uncertainty;
- alternative explanations;
- stronger reviewer pass.

---

# 6. Stop Conditions

Do not continue to strong scientific conclusions when:

- source data are absent;
- claimed experiment is undocumented;
- key metric is undefined;
- novelty depends on unverified literature;
- causal wording lacks causal design;
- central variables are undefined.

Instead state the exact missing element.

---

# 7. Output Strategy

When DIAGNOSE is active:

1. do not immediately rewrite;
2. first produce the diagnostic map;
3. rank defects by severity;
4. identify missing evidence;
5. recommend repair order.

For a revision request, diagnosis can remain internal or compact; proceed to the authorized edits in the same task. Expose only findings and coverage details needed at the requested scale.

When WRITE is active:

1. draft only from known evidence;
2. mark missing inputs;
3. avoid fabricated completeness.

When REVIEW_CHECK is active:

1. behave as a skeptical scientific reviewer;
2. identify fatal and major methodological issues before stylistic ones.

---

# 8. Orchestrator Decision Matrix

| Situation | Execution | Research modules | Extra modules |
|---|---|---|---|
| Existing ML article | DIAGNOSE + HARDEN | ML_DS + EXPERIMENTAL | SOURCES + REVIEWER |
| Engineering report | WRITE/REWRITE | ENGINEERING | EVIDENCE + REVIEWER |
| Dissertation chapter | DIAGNOSE + REWRITE | DISSERTATION + domain | SOURCES + REVIEWER |
| Literature review | WRITE/CRITIQUE | REVIEW | SOURCES |
| Mathematical proof | WRITE/CRITIQUE | MATHEMATICAL | REVIEWER |
| Numerical simulation | WRITE/HARDEN | COMPUTATIONAL | EXPERIMENTAL + REVIEWER |
| Student thesis | STRUCTURE/WRITE | EDUCATIONAL + domain | SOURCES |
| System architecture study | WRITE/HARDEN | SYSTEM_DESIGN | EVIDENCE + REVIEWER |

---

# 9. Final Orchestrator Audit

Before final output ask:

- Was the correct research mode selected?
- Were unnecessary modules avoided?
- Were missing facts left explicit rather than invented?
- Was diagnostics used where revision required diagnosis?
- Was the reviewer pass applied to substantial claims?
- Are conclusions proportional to evidence?
- Is actual reading coverage explicit, with no absence claims about unread material?
- Do contribution names match the defined and evaluated artifacts?
- Were substantive original units accounted for, including those absent from the claim registry?
- Does the report depth match the requested scale, and are inapplicable checks distinguished from missing evidence?
- Were earlier user/reviewer corrections addressed or explicitly left open with a reason?
- Did substantive changes propagate to dependent sections and references?
- Were changed statements checked for meaning, including new unsupported assertions and unjustified weakening?
- For extended work, does the working state reflect the actual current sources/output and identify checks invalidated by new material?
- Was the requested deliverable supplied in full within the agreed scope, rather than silently replaced by a summary or outline?


---

# 10. Claim Registry Activation

Load `claims.md` when one or more of the following applies:

- rigor level is LEVEL 3 or LEVEL 4;
- novelty is claimed;
- causal claims are present;
- the manuscript contains many quantitative conclusions;
- dissertation consistency is being checked;
- the user requests traceability;
- peer-review preparation is requested.

Use `claims.yaml` as the recommended persistent registry format.

For short texts, claim tracking may remain internal.

Before finalization:

1. verify that major conclusions map to supported claims;
2. verify that supported claims map to evidence or sources;
3. prohibit unsupported claims from entering conclusions;
4. check claim scope against actual evidence.


---

# 11. Statistical Validator Activation

Load `statistics.md` when:

- quantitative experimental comparisons are present;
- repeated runs or measurements are used;
- statistical significance is claimed;
- confidence intervals or uncertainty estimates are required;
- correlations or regressions affect conclusions;
- ML/DS models are quantitatively compared;
- dissertation-grade quantitative evidence is being reviewed;
- claim status depends on statistical support.

Recommended order:

```text
evidence
→ statistics
→ claims
→ reviewer
```

If statistical validation materially fails, downgrade affected claims before finalizing conclusions.


---

# 12. Claim Registry Validation Gate

If `claims.yaml` is active:

1. validate structure with `schemas/claims.schema.json`;
2. run `scripts/validate_claims.py`;
3. repair broken references and status conflicts;
4. block unsupported claims from conclusions;
5. only then proceed to reviewer-pass.

A registry with validation errors is not considered ready for final scientific output.
