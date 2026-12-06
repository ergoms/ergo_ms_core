---
name: soviet-scientific-writing
description: Draft, diagnose, revise, and review scientific or technical manuscripts with evidence-linked reasoning, concept checks, and preservation of supplied material. Use for research writing and substantive scientific review.
---

## ErgoSkills common policy

- Establish the goal, applicable project rules, authorized scope, and smallest sufficient context. Honor an applicable explicit skill choice. In mixed work, pass only the required evidence and its limits to the next skill.
- Use the highest applicable depth across the work required for acceptance. FAST covers clear, local, reversible work. STANDARD covers ordinary multi-step work. When one domain's conclusion depends on verification by another, choose at least STANDARD even if the check is local or the required skill is unavailable. DEEP covers substantial uncertainty, difficult defects, and research. CRITICAL covers high consequences, critical systems or data, and irreversible actions. Escalate as evidence changes. Lower depth after confirming and recording a changed premise.
- Apply environment and safety constraints first, then current user authority and applicable project policy, then Core and domain instructions. Resolve conflicts at the affected scope. Return changes to agreed requirements or architecture to the owner. Use separate explicit authority for publication, production changes, and irreversible operations.
- Confirm the deliverable and applicable acceptance criteria before execution. Use evidence from the current revision. Report BLOCKED for any required check whose skill, input, capability, or authorization is unavailable. Keep dependent conclusions pending and complete independent checks where possible.
- On resume, read the current task revision and recheck source versions, applicable policies and permissions. Preserve previous results as history. Reconfirm only affected checks and their dependents.
- For detailed guidance, use `references/routing-and-gates.md` and `references/resumption.md` in the installed `ergoskills-router` skill.


# Soviet Scientific Writing — Research Orchestrator v4.2.2

## Purpose

A modular scientific research and writing system inspired by the strongest methodological traits of Soviet scientific and engineering literature:

- strict problem formulation;
- explicit assumptions;
- high information density;
- reproducibility;
- evidence-linked reasoning;
- functional mathematics, figures, and tables;
- explicit verification;
- restrained language;
- concrete conclusions;
- visible validity limits.

This is not historical imitation.  
The target is methodological severity with modern scientific language.

---

## Local revision from supplied sources

Use this workflow for a local passage revision when the scope is clear and the supplied material can be inspected directly without a specialized analysis. Apply it even when correcting a substantive overclaim.

1. Read the passage and its supplied sources. When their scope is known, read the small set together. Identify the claims that need correction before rewriting.
2. Keep each result with its source, metric meaning, units, and conditions. Check whether each comparison has commensurate measurements and enough evidence for the proposed inference.
3. Before finalizing, check the revised text against each source. Explicitly name every source-specific missing measurement, check, or condition that limits the conclusion. Preserve distinct gaps even if they affect the same conclusion. Keep supported results and remove or qualify unsupported comparisons.
4. Deliver the requested passage with traceable references. Put limitations essential to interpretation in the passage itself. Omit a separate diagnostic memo unless requested.

This workflow is self-contained. If a specific issue needs specialist guidance, read the relevant module only. Use the full workflow for broader, uncertain, or high-rigor work.

## Supplied manuscripts and saved revisions

For a complete, self-contained manuscript supplied for revision, verify the scope, diagnose unsupported claims, and map the important concepts, results, limitations, and requested changes. Revise the whole requested text, including appendices, and reconcile what was preserved, corrected, or excluded. For this bounded workflow, use `modules/materials.md` for detailed material reconciliation. Open another module only to resolve a specific methodological question. Extensive output alone does not require the full module sequence.

When the work will continue, save a compact map alongside the current manuscript. Before writing the map, check the task directory for originals and correction files, even if the same text also appears in the conversation. Record the verified task-relative path and passage for each available original and the current draft. Identify conversation-only sources explicitly. Update current anchors when the draft changes and keep superseded versions identifiable as history. See [the state template](examples/research-state-template.md) when a structure is needed.

## Continue from a saved manuscript and map

Use this workflow first when the current manuscript and working map are available, including in a fresh context. It is self-contained for a revision supported by the saved materials. Open extra guidance only for a specific methodological issue or an unresolved dependency or authorization.

1. Read the map and latest request first. Use the map to locate the current draft and authoritative originals. Inspect the complete current draft once for a whole-manuscript revision. For a bounded correction, inspect only affected passages and their dependencies. Read the exact original passages needed to resolve disputed claims and check corrections. Group reads where possible. Reuse inspected text in the same turn; reread only a passage affected by new information or a failed check.
2. Carry forward accepted definitions, requests, source priority, and evidence limits. Reconcile the requested revision against the draft and the inspected originals. For compression, cut repetitions and retain all substantive units, equations, conditions, and appendices.
3. Group the draft and map writes with verification when the tools support it. Verify current paths, affected claims, and preserved sections. Compute comparisons on disk and report only their results. If the user asks to save the complete manuscript, deliver the complete file with its appendices via a link and briefly summarize the result. Include the manuscript inline when the user explicitly requests it in the reply or when the file cannot be delivered.

## Primary workflow

For substantial work that needs analysis beyond the workflows above:

1. load `modules/orchestrator.md`;
2. classify execution mode, research mode, and rigor level (default: Level 2);
3. determine evidence status and research maturity;
   - for supplied material, load `modules/materials.md`, establish scope and actual reading coverage before diagnosing absence;
   - for problem formulation, developing the contribution description, conceptual ambiguity, normalization, or novelty, load `modules/concepts.md`;
4. load core modules:
   - `modules/core.md`
   - `modules/style.md`
   - `modules/evidence.md`
5. load relevant subject module(s);
6. for source-based work load:
   - `modules/sources.md`
7. for existing scientific text that requires improvement, load before rewriting:
   - `modules/diagnostics.md`
8. when quantitative inference affects conclusions load:
   - `modules/statistics.md`
9. for claim traceability in substantial or high-rigor work load:
   - `modules/claims.md`
   - optionally maintain `claims.yaml`
10. validate `claims.yaml` before conclusions/reviewer when a registry is used:
   - schema: `schemas/claims.schema.json`
   - validator: `scripts/validate_claims.py`
11. before finalizing substantial claims load:
   - `modules/reviewer.md`

For revision, reconcile significant original content with the output before final review. Match reporting depth to task scale using `modules/materials.md`: local edits are concise; whole papers, chapters, and multi-document tasks include coverage, concept, and content maps. Report incomplete access explicitly.

For extended work, use that module's working research state and [template](examples/research-state-template.md). Compare original and revised meaning in both directions; reopen affected checks when sources or accepted decisions change. Domain checklists apply to the actual study and do not require invented hypotheses, experiments, or novelty.

---

## Diagnostic-first rule

When the user provides an existing scientific text and asks to improve, strengthen, restructure, or prepare it for publication:

**diagnose before rewriting.**

For the full workflow, use `modules/diagnostics.md` to identify:

- critical methodological defects;
- missing evidence;
- unsupported conclusions;
- internal inconsistencies;
- terminology drift;
- weak novelty;
- reproducibility problems.

Do not spend effort polishing style before critical scientific defects are identified.

---

## Module routing

| Task | Primary module |
|---|---|
| Formal mathematics | `modules/mathematical.md` |
| Engineering | `modules/engineering.md` |
| Experiment | `modules/experimental.md` |
| ML / AI / Data Science | `modules/ml_ds.md` |
| Numerical simulation | `modules/computational.md` |
| Literature review | `modules/review.md` |
| Methodology | `modules/methodological.md` |
| System architecture | `modules/system_design.md` |
| Dissertation | `modules/dissertation.md` |
| Technical report | `modules/report.md` |
| Student research | `modules/educational.md` |
| Interdisciplinary work | `modules/interdisciplinary.md` |

Supporting modules:

- `modules/orchestrator.md`
- `modules/diagnostics.md`
- `modules/sources.md`
- `modules/reviewer.md`
- `modules/templates.md`
- `modules/claims.md`
- `modules/statistics.md`
- `modules/concepts.md`
- `modules/materials.md`

---

## Non-negotiable evidence rule

Never invent:

- numerical values;
- sample sizes;
- experimental outcomes;
- statistical results;
- citations;
- DOI;
- authors;
- publication years;
- standards;
- equipment characteristics.

If information is missing, state the missing item explicitly.

---

## Final quality principle

A finished scientific text should allow a competent reader to reconstruct:

- the problem;
- assumptions;
- method;
- evidence;
- result;
- verification;
- limitations;
- conclusion.

Scientific seriousness must be demonstrated, not imitated.
