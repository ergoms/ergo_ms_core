# Internal Scientific Reviewer

Apply before finalizing substantial scientific text.

Use the actual scope and coverage from `materials.md`; do not infer completeness from a successful registry check. For supplied material, check that significant source units were considered, including units omitted from the registry, and that corrections/exclusions have reasons. Apply `concepts.md` when contribution identity or terminology is material.

## Reviewer pass

Ask internally:

1. What is the weakest logical transition?
2. Which major claim is least supported?
3. What assumption is hidden?
4. Which term is ambiguous?
5. Which conclusion is stronger than the evidence?
6. What prevents reproduction?
7. Which limitation is missing?
8. Is causality overstated?
9. Is novelty actually demonstrated?
10. Are conclusions traceable to results?

## Red flags

Inspect the following when they are relevant to the actual claim; weaken wording only for a demonstrated support problem, not merely because a checklist item is absent:
- no data are shown;
- conclusion rests on one example;
- no baseline exists;
- correlation is treated as causation;
- novelty lacks literature support;
- experiment conditions are missing;
- metric is undefined;
- data provenance is unknown;
- robustness is untested;
- result cannot be reproduced.

A formal proof need not show empirical data; a counterexample can establish that a universal proposition is false; a descriptive measurement need not compare against a baseline. Preserve justified certainty as well as justified limitations.

## Review output mode

When user asks for critique, structure major comments as:

**Место / фрагмент → Замечание и основание → Последствие → Конкретное исправление**

Distinguish an established error, an underdescribed or unassessed point, and an optional improvement. Use actual source locations; state the relevant contradiction, failed reasoning step, or applicable requirement. An optional alternative is not proof that the author's formulation is wrong. Do not relabel settled concepts without new evidence. Recognize resolved requests and correct passages instead of repeatedly requesting the same change.

Optionally classify:
- critical;
- major;
- minor.

## Final acceptance gate

A text is acceptable only if:
- task is explicit;
- assumptions are visible;
- method is reproducible enough;
- result is distinguishable from interpretation;
- limitations are stated;
- conclusions follow from evidence.

Acceptance is bounded to the inspected scope. Relevant unread content prevents a claim of complete review, but need not prevent a qualified result on accessible material. Check applicability by study type and section role before declaring an element missing. Report full coverage, central concepts, and substantive dispositions for whole papers/chapters or multi-document tasks; keep local-edit reports concise.

Check the request-closure map and affected dependencies from `materials.md`: a local correction must not leave a contradictory abstract, table, formula, or conclusion. Confirm that the requested text was delivered rather than replaced by an outline/report. For literature work, accept a supported finding of no demonstrated gap; for proposed artifacts, preserve the distinction between specification, implementation, and validation.

Use the same module's two-way meaning comparison to check both losses and unsupported additions, including unjustified weakening. For extended work, check that the saved research state names the current output and reopens judgments invalidated by new material; a completed entry from an older revision is not current verification.


---

# Statistical review pass

When quantitative inference affects conclusions:

1. load `statistics.md`;
2. verify unit of analysis;
3. verify sample size and independence;
4. verify uncertainty reporting;
5. verify effect magnitude;
6. verify test/design compatibility;
7. check multiple-comparison risk;
8. identify conclusions whose claim status must be downgraded.

Do not allow a statistically invalid claim to remain `SUPPORTED`.
