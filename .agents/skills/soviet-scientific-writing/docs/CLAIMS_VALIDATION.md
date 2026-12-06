# claims.yaml Validation

The Claim Registry uses two validation layers.

Install the existing dependencies from the repository root with `python -m pip install -r requirements.txt`. The commands below run from that directory.

## 1. Structural validation

File:

`schemas/claims.schema.json`

The JSON Schema validates:

- mandatory top-level fields;
- mandatory claim fields;
- accepted claim types;
- accepted claim statuses;
- evidence levels E0–E5 and `NOT_APPLICABLE`;
- statistical validation statuses;
- ID syntax;
- basic entity structures;
- boolean `allowed_in_conclusions`;
- expected list/object types.

A claim must contain at least:

```yaml
id:
statement:
type:
status:
evidence_level:
evidence:
sources:
scope:
limitations:
manuscript_locations:
supports:
depends_on:
allowed_in_conclusions:
```

Structural errors stop semantic processing. Invalid root/claim/entity types produce normal validation reports rather than attribute/type exceptions.

Before schema validation, a safe YAML loader rejects duplicate explicit mapping keys, including duplicates inside merged mappings. The loading error identifies the conflicting key and source location; the last value is not silently selected. Recursive YAML merges also fail with a loading error. Safe anchors, merge sequences, and explicit overrides of merged defaults preserve their usual precedence. These failures return exit code `2` with `LOAD_ERROR` in the normal text/JSON report.

`evidence_level: NOT_APPLICABLE` is available when the empirical scale does not describe the justification, such as a formal proof. A non-blank explanation in existing `notes` is then required by semantic validation. Its description in the top-level `evidence_levels` dictionary is optional. E0–E5 definitions remain required; no new universally required fields were added. The validator checks that a reason is supplied, not that its scientific reasoning is correct.

## 2. Semantic validation

File:

`scripts/validate_claims.py`

Run:

```bash
python scripts/validate_claims.py claims.yaml \
  --schema schemas/claims.schema.json
```

The semantic validator checks:

### ID uniqueness

Every entity and claim ID must be unique.

### Evidence references

Every ID in:

- `claim.evidence`
- `result.evidence`
- `claim.depends_on`

must resolve to a declared registry object where applicable.

Typed fields are stricter:

- `task_ids` → `entities.tasks`
- `result_ids` → `entities.results`
- `novelty_ids` → `entities.novelty`
- `defended_proposition_ids` → `entities.defended_propositions`

### Conclusion safety

Claims with status:

- `UNSUPPORTED`
- `CONFLICTING`
- `PENDING_VERIFICATION`

must satisfy:

```yaml
allowed_in_conclusions: false
```

and must not reference a conclusion ID through `supports`.

Claims marked `PARTIALLY_SUPPORTED` may be used only with qualified wording and should contain explicit limitations.

### Supported claims require support

A `SUPPORTED` claim must reference at least one item through:

- `evidence`, or
- `sources`.

The same requirement applies to `PARTIALLY_SUPPORTED` claims allowed in conclusions. The evidence chain must reach an entity from `experiments`, `evidence`, or `sources`, or a source reference on a claim. Results and other claims are intermediate nodes, not evidence roots merely because they exist. A task, novelty item, conclusion, empty intermediate result, or `depends_on` link alone cannot establish support.

### Dependency graph

The graph includes `claim.evidence`, `claim.depends_on`, and `result.evidence`. Self-reference and cycles are errors, even when a cycle also has an independent evidence branch. Traversal is iterative, including long chains of intermediate results.

A supported or conclusion-eligible claim must not reach a claim marked `UNSUPPORTED`, `CONFLICTING`, `PENDING_VERIFICATION`, or statistically `INVALID` through these links. A referenced partially supported claim still needs an actual evidence root when used to justify a downstream conclusion. Whether it supports the precise strength of the downstream wording requires scientific review.

Only evidence links propagate evidence roots; dependency links are checked for consistency but do not replace evidence. The program does not verify the contents of a declared table, experiment, proof, or source.

### Sources and declared vocabularies

With a non-empty `entities.sources` catalog, every `claim.sources` entry must resolve to it. With no catalog or an empty catalog, external references remain accepted for compatibility but produce `UNVERIFIED_SOURCE` warnings. The program does not fetch URLs or verify a citation's existence or relevance.

Claim types must belong to `claim_types`; claim and novelty statuses must belong to `statuses`. If `statistical_validation_statuses` is supplied, used statistical statuses must belong to it. E0–E5 are enforced by the schema and its required dictionary entries; `NOT_APPLICABLE` is the built-in extension whose dictionary description is optional.

Top-level `validation_rules` descriptions document scientific obligations. They are not interpreted or executed as code. Causality, novelty, source accuracy, and manuscript coverage require the corresponding skill modules.

### Orphan conclusions

Every declared conclusion must have at least one eligible supporting claim:

- status `SUPPORTED` or `PARTIALLY_SUPPORTED`;
- `allowed_in_conclusions: true`;
- conclusion ID present in that claim's `supports`.

### Statistical conflicts

A claim cannot remain `SUPPORTED` and conclusion-eligible when:

```yaml
statistical_validation:
  status: INVALID
```

E4 with absent statistical review or a `PENDING`/`PARTIAL` statistical status produces `STATISTICAL_REVIEW_PENDING`. This is a warning, not a blanket prohibition of descriptive results while inferential review is unfinished. The synthetic root example uses E3 / `PARTIALLY_SUPPORTED` and explicitly qualifies the comparison.

## Exit codes

- `0` — valid;
- `1` — structural or semantic validation errors;
- `2` — input/schema loading, decoding, parsing, or schema-definition failure.

`--json` always uses the existing report keys for these handled failures:

```json
{"valid": false, "errors": ["LOAD_ERROR: ..."], "warnings": [], "claims": 0}
```

`claims` is the number of entries when a claims list is available during validation, otherwise zero; loading failures report zero. In text mode, errors are included in the normal printed report. Argument-parser usage errors retain argparse's standard behavior. Warnings do not change a zero exit code.

## Compatibility with v4.1

Registry version 1, existing CLI flags/report keys/exit codes, E0–E5, and valid existing field shapes remain supported. `NOT_APPLICABLE` requires the new schema and validator together; older validators will reject it. Cyclic, unrooted, blocked-dependent, or undeclared-vocabulary records that previously passed can now fail intentionally. External sources without a catalog remain supported with warnings. There are no new package dependencies.

Version 4.2.1 additionally rejects duplicate explicit YAML keys that older loaders silently overwrote. Make the intended value explicit before revalidating; anchors and intentional merge overrides do not require conversion.

Version 4.2.2 does not change the registry schema or validator interface. Its optional `research-state.md` is a separate manuscript-work checkpoint and is not input to this program. After a source or manuscript changes, update affected registry records through scientific review and rerun validation; a previously valid registry can still describe a superseded draft.

## CI usage

The validator can be used as a repository quality gate:

```bash
python scripts/validate_claims.py claims.yaml \
  --schema schemas/claims.schema.json
```

A non-zero exit code should fail the CI job.

The repository workflow also runs the full automatic suite:

```bash
python -m unittest discover -s tests -p "*.py" -v
```

The direct smoke-test entrypoint remains available: `python tests/smoke_validate_claims.py`. Tests use the current Python interpreter and automatically cleaned temporary files. Package checks cover schema validity, versions, frontmatter, and resource links. Behavioral writing tasks and their rubric are separate in `tests/behavioral/`; they are not counted as Python test passes.

## Design principle

JSON Schema validates form.

The Python validator validates scientific registry logic.

Both layers are required because cross-reference integrity and conclusion eligibility cannot be expressed cleanly through JSON Schema alone.
