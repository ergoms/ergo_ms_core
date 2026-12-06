# Claim Registry

The Claim Registry is a traceability layer for scientific statements.

Its purpose is to connect every important claim to:

- its type;
- its evidence;
- its source;
- its confidence / evidence level;
- its applicability limits;
- its location in the manuscript;
- the conclusions or defended propositions that depend on it.

The registry prevents unsupported escalation from observation to interpretation, causality, novelty, or generalization.

---

# 1. Core Principle

A scientific manuscript should not contain important claims that cannot be traced to evidence.

Preferred chain:

**evidence → result → claim → conclusion**

For dissertation-grade work:

**task → result → claim → novelty → defended proposition → conclusion**

The Claim Registry makes these chains explicit.

---

# 2. When to Use

Use the registry for:

- research articles;
- dissertations;
- technical reports;
- ML/DS papers;
- experimental studies;
- literature reviews;
- complex engineering studies;
- manuscripts with many quantitative conclusions.

For short texts, the registry may remain internal.

For large works, it may be maintained as a separate YAML file.

---

# 3. Claim Types

Recommended claim types:

- `FACT` — externally verifiable fact;
- `DEFINITION` — formal definition;
- `ASSUMPTION` — modeling or methodological assumption;
- `HYPOTHESIS` — testable hypothesis;
- `RESULT` — direct result of analysis, experiment, calculation, or proof;
- `INTERPRETATION` — explanation of a result;
- `CAUSAL` — causal statement;
- `COMPARISON` — comparison between methods, systems, or conditions;
- `GENERALIZATION` — extension beyond directly observed conditions;
- `NOVELTY` — claim of scientific contribution or novelty;
- `LIMITATION` — validity constraint;
- `RECOMMENDATION` — applied recommendation derived from evidence.

---

# 4. Evidence Levels

For empirical evidence, the following scale is available:

- `E0` — assertion or unsupported opinion;
- `E1` — theoretical rationale;
- `E2` — single observation / experiment;
- `E3` — repeated experiment or consistent multi-case evidence;
- `E4` — statistically robust result;
- `E5` — independent verification / replication.

This is not a universal ranking of scientific validity. For formal proofs, analytical derivations, or other claims to which the empirical scale does not apply, use `NOT_APPLICABLE`. Explain the reason in a non-blank `notes` entry and identify the proof, calculation, or source supporting any supported/conclusion-eligible claim. An optional `NOT_APPLICABLE` description can be added to the registry's `evidence_levels` dictionary. The existing E0–E5 definitions remain required for compatibility.

`NOT_APPLICABLE` is not an evidence strength or an exemption from review. Check definitions, assumptions, proof steps, or the appropriate domain-specific justification. Choose `SUPPORTED` only when those checks justify it. Do not map a proved theorem to tentative wording because experiments are absent.

Evidence level does not replace methodological judgment.

A causal claim supported only by repeated correlation should not be promoted merely because multiple observations exist.

---

# 5. Required Claim Fields

Each substantial claim should contain:

- `id`
- `statement`
- `type`
- `status`
- `evidence_level`
- `evidence`
- `sources`
- `scope`
- `limitations`
- `manuscript_locations`
- `supports`
- `depends_on`
- `allowed_in_conclusions`

Optional fields:

- `notes` (required with a non-blank explanation when `evidence_level` is `NOT_APPLICABLE`)
- `task_ids`
- `result_ids`
- `novelty_ids`
- `defended_proposition_ids`
- `confidence`
- `review_status`

---

# 6. Status Values

Use:

- `SUPPORTED`
- `PARTIALLY_SUPPORTED`
- `UNSUPPORTED`
- `CONFLICTING`
- `PENDING_VERIFICATION`

A claim marked `UNSUPPORTED` should not appear as an established conclusion.

A claim marked `PARTIALLY_SUPPORTED` should be linguistically weakened.

---

# 7. Language Calibration

Recommended mapping:

Apply the following language examples only to relevant empirical claims, after inspecting their actual support. A level label alone does not establish significance, causality, or generalizability. For `NOT_APPLICABLE`, choose language according to the actual proof or other justification and its limitations.

## E0–E1
Use:
- предполагается;
- возможно;
- может быть связано;
- теоретически ожидается.

## E2
Use:
- наблюдается;
- в проведённом эксперименте получено;
- для исследованного случая показано.

## E3
Use:
- показано в серии экспериментов;
- воспроизводимо наблюдается;
- подтверждено повторными измерениями.

## E4
Use:
- устойчиво подтверждается;
- статистически значимое различие установлено;
- результат сохраняется в серии независимых запусков.

## E5
Use:
- подтверждено независимой проверкой;
- результат воспроизведён независимо.

Do not use language stronger than the evidence permits.

---

# 8. Claim Traceability

Each conclusion should reference one or more claim IDs.

Example:

```text
Conclusion C-OUT-03
    ← CLM-014
    ← CLM-021
```

Each novelty statement should also point to claims and source comparison.

Example:

```text
NOV-02
    ← CLM-031 (new method behavior)
    ← CLM-032 (baseline comparison)
    ← literature gap G-04
```

---

# 9. Literature Claims

For literature-derived claims, distinguish:

- what the paper explicitly states;
- what can reasonably be inferred;
- what the current manuscript interprets.

Do not write:

> Source [12] proves that method X is universally superior.

unless the source actually establishes that proposition.

A source existing near a sentence is not sufficient evidence.

---

# 10. Causal Claims

A `CAUSAL` claim requires stronger checks.

Record:

- intervention or experimental manipulation;
- control condition;
- plausible alternatives;
- theoretical mechanism;
- confounders;
- whether causal identification is actually justified.

If not justified, downgrade the claim to `INTERPRETATION` or `COMPARISON`.

---

# 11. Generalization Claims

A `GENERALIZATION` claim should explicitly record:

- training / study domain;
- tested domain;
- target domain;
- evidence for transfer;
- known distribution differences.

A result from one dataset or one laboratory condition should not silently become a universal conclusion.

---

# 12. Novelty Claims

A `NOVELTY` claim must link to:

- prior art;
- identified limitation;
- exact proposed difference;
- evidence that the difference matters.

Preferred structure:

**prior approach → limitation → proposed difference → demonstrated effect**

Do not use "впервые" unless the literature review supports it.

---

# 13. Claim Review Rules

During diagnostics or reviewer pass:

1. Find major conclusions.
2. Locate corresponding claims.
3. Check evidence for each claim.
4. Check source validity.
5. Check scope.
6. Check whether language exceeds evidence.
7. Check whether unsupported claims are used downstream.
8. Reconcile against the original content map from `materials.md`; identify significant claims omitted from the registry.
   - Compare the meaning of current manuscript assertions with their recorded statements and sources; a valid registry can be stale after editing. Update affected entries before revalidation.
9. Use `concepts.md` when the artifact named in a claim differs from the artifact actually described or evaluated.

Flag:

- orphan conclusion — no supporting claim;
- orphan claim — no evidence;
- scope inflation — claim broader than evidence;
- causal inflation — interpretation presented as causation;
- novelty inflation — difference presented as novelty without literature support;
- citation mismatch — cited source does not support claim.

---

# 14. YAML Registry

Recommended file:

`claims.yaml`

The canonical structure is provided in the repository root example file.

Minimal entry:

```yaml
claims:
  - id: CLM-001
    statement: "The proposed method improved macro-F1 relative to the baseline."
    type: COMPARISON
    status: SUPPORTED
    evidence_level: E4
    evidence:
      - EXP-03
      - TAB-04
    sources: []
    scope:
      dataset: "Dataset A"
      conditions: "Test split v1"
    limitations:
      - "Generalization to other datasets was not tested."
    manuscript_locations:
      - "Results §4.2"
    supports:
      - "CONCLUSION-02"
    depends_on:
      - "RES-007"
    allowed_in_conclusions: true
```

---

# 15. Orchestrator Integration

The orchestrator should activate the Claim Registry when:

- rigor level is 3 or 4;
- the manuscript contains many quantitative conclusions;
- novelty is claimed;
- causal language is present;
- dissertation consistency is checked;
- the user explicitly requests traceability;
- the manuscript is being prepared for peer review.

For smaller work, maintain the registry internally and expose it only if useful.

---

# 16. Diagnostic Integration

Diagnostics should identify:

- unsupported claims;
- claims without evidence;
- conclusions without claim support;
- claims with overly broad scope;
- contradictory claims;
- claims whose status changed after new evidence.

---

# 17. Final Rule

The Claim Registry is not a citation manager.

It is a scientific traceability system.

Its purpose is to answer:

> What exactly are we claiming, what supports it, how strong is the support, and where are we allowed to use that claim?


---

# 18. Registry Validation

When `claims.yaml` is used, validate it before reviewer-pass and before final conclusions.

Use:

- `schemas/claims.schema.json` for structural validation;
- `scripts/validate_claims.py` for semantic and cross-reference validation.

Hard rules:

1. Every claim must contain all required fields defined by the schema.
2. Claim type, status, evidence level, and statistical status must use declared values.
3. All IDs must be globally unique.
4. Evidence and dependency references must resolve.
5. Typed references must point to the correct entity class.
6. A `SUPPORTED` claim must have evidence or a source.
7. `UNSUPPORTED`, `CONFLICTING`, and `PENDING_VERIFICATION` claims:
   - must have `allowed_in_conclusions: false`;
   - must not support conclusion entities.
8. Every conclusion must have at least one eligible supporting claim.
9. A statistically `INVALID` claim cannot remain conclusion-eligible.
10. Validation errors must be repaired before final reviewer-pass.

Additional registry checks in v4.2:

- evidence/dependency chains must not contain self-reference or cycles, including through intermediate results;
- supported or conclusion-eligible claims must reach declared evidence/experiment/source artifacts or an external source through evidence/source links; a dependency or a task/conclusion reference alone is not support;
- these claims must not depend, directly or indirectly, on blocked claims or statistically invalid claims;
- a partially supported claim allowed in conclusions still needs evidence or sources;
- claim types/statuses, novelty statuses, and statistical statuses must respect the declared vocabularies; the statistical vocabulary remains optional;
- references without a non-empty source catalog are allowed with `UNVERIFIED_SOURCE` warnings; cataloged sources must resolve;
- E4 with absent or pending/partial statistical review produces a warning.

See `../docs/CLAIMS_VALIDATION.md` for the exact CLI contract and checks. The validator checks recorded structure and dependencies, not the truth of a proof, source, or experiment. Natural-language `validation_rules` are documentation, not executable rules.

The schema verifies structure; the semantic validator verifies registry logic.
