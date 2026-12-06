#!/usr/bin/env python3
"""
Validate a Scientific Claim Registry (claims.yaml).

Validation layers:
1. JSON Schema structure.
2. Global ID uniqueness.
3. Cross-reference integrity.
4. Claim/evidence consistency.
5. Conclusion-safety rules:
   - UNSUPPORTED / CONFLICTING / PENDING_VERIFICATION claims cannot be
     allowed in conclusions and cannot support conclusion entities.
6. Every conclusion must be supported by at least one eligible claim.
7. Evidence roots, acyclic dependencies, and declared vocabularies.
"""

from __future__ import annotations

import argparse
from collections import deque
import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


BLOCKED_CONCLUSION_STATUSES = {
    "UNSUPPORTED",
    "CONFLICTING",
    "PENDING_VERIFICATION",
}
ELIGIBLE_CONCLUSION_STATUSES = {
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
}


class UniqueKeySafeLoader(yaml.SafeLoader):
    """Reject ambiguous explicit keys while preserving YAML merge precedence."""

    def __init__(self, stream):
        super().__init__(stream)
        self._checked_mappings = set()
        self._active_merges = set()

    def flatten_mapping(self, node):
        if node in self._active_merges:
            raise yaml.constructor.ConstructorError(
                "while reading a mapping", node.start_mark,
                "recursive YAML merge", node.start_mark,
            )
        if node not in self._checked_mappings:
            seen = set()
            merge_key = object()
            for key_node, _ in node.value:
                if key_node.tag == "tag:yaml.org,2002:value":
                    key_node.tag = "tag:yaml.org,2002:str"
                key = merge_key if key_node.tag == "tag:yaml.org,2002:merge" else self.construct_object(key_node)
                try:
                    duplicate = key in seen
                    seen.add(key)
                except TypeError as exc:
                    raise yaml.constructor.ConstructorError(
                        "while reading a mapping", node.start_mark,
                        "unhashable mapping key", key_node.start_mark,
                    ) from exc
                if duplicate:
                    raise yaml.constructor.ConstructorError(
                        "while reading a mapping", node.start_mark,
                        f"duplicate mapping key: {key_node.value!r}", key_node.start_mark,
                    )
            self._checked_mappings.add(node)
        self._active_merges.add(node)
        try:
            super().flatten_mapping(node)
        finally:
            self._active_merges.remove(node)


def load_yaml(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return yaml.load(f, Loader=UniqueKeySafeLoader)


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def fmt_path(path_parts):
    return ".".join(str(x) for x in path_parts) or "<root>"


def schema_validate(data, schema):
    errors = []
    validator = Draft202012Validator(schema)
    for err in sorted(validator.iter_errors(data), key=lambda e: fmt_path(e.absolute_path)):
        errors.append(
            f"SCHEMA {fmt_path(err.absolute_path)}: {err.message}"
        )
    return errors


def collect_entities(data):
    """Return mapping id -> (category, object)."""
    registry = {}
    duplicates = []

    entities = data.get("entities", {}) or {}
    for category, items in entities.items():
        if not isinstance(items, list):
            continue
        for obj in items:
            if not isinstance(obj, dict):
                continue
            obj_id = obj.get("id")
            if not obj_id:
                continue
            if not isinstance(obj_id, str):
                duplicates.append(f"INVALID_ID entities.{category}: ID must be a string")
                continue
            if obj_id in registry:
                duplicates.append(
                    f"DUPLICATE_ID {obj_id}: declared in both "
                    f"{registry[obj_id][0]} and entities.{category}"
                )
            else:
                registry[obj_id] = (f"entities.{category}", obj)

    for obj in data.get("claims", []) or []:
        if not isinstance(obj, dict):
            continue
        obj_id = obj.get("id")
        if not obj_id:
            continue
        if obj_id in registry:
            duplicates.append(
                f"DUPLICATE_ID {obj_id}: declared in both "
                f"{registry[obj_id][0]} and claims"
            )
        else:
            registry[obj_id] = ("claims", obj)

    return registry, duplicates


def graph_validate(registry, claims, source_ids):
    """Check logical dependencies separately from evidence reachability.

    Declared artifacts are structural evidence roots, not verified scientific
    facts. A dependency alone cannot replace an evidence/source reference.
    Iterative traversal supports chains longer than Python's recursion limit.
    """
    graph = {}
    reverse_evidence = {}
    rooted = set()
    errors = []
    root_categories = {"entities.experiments", "entities.evidence", "entities.sources"}
    for obj_id, (category, obj) in registry.items():
        if category in root_categories:
            rooted.add(obj_id)
        if category not in {"claims", "entities.results"}:
            continue
        evidence = obj.get("evidence", [])
        dependencies = obj.get("depends_on", []) if category == "claims" else []
        graph[obj_id] = sorted(set(evidence + dependencies) & registry.keys())
        for ref in evidence:
            reverse_evidence.setdefault(ref, set()).add(obj_id)
        if category == "claims" and any(
            not source_ids or ref in source_ids for ref in obj["sources"]
        ):
            rooted.add(obj_id)

    # Only evidence edges propagate support. Tasks and conclusions are not roots.
    queue = deque(sorted(rooted))
    while queue:
        for parent in sorted(reverse_evidence.get(queue.popleft(), ())):
            if parent not in rooted:
                rooted.add(parent)
                queue.append(parent)

    # Iterative DFS reports back edges, including direct self-reference.
    finished = set()
    for start in sorted(graph):
        if start in finished:
            continue
        path = [start]
        positions = {start: 0}
        stack = [iter(graph[start])]
        while stack:
            target = next(stack[-1], None)
            if target is None:
                node = path.pop()
                finished.add(node)
                positions.pop(node)
                stack.pop()
            elif target in positions:
                cycle = path[positions[target]:] + [target]
                errors.append(f"DEPENDENCY_CYCLE {' -> '.join(cycle)}")
            elif target in graph and target not in finished:
                positions[target] = len(path)
                path.append(target)
                stack.append(iter(graph[target]))

    for claim in claims:
        if claim["status"] != "SUPPORTED" and not claim["allowed_in_conclusions"]:
            continue
        cid = claim["id"]
        if cid not in rooted:
            errors.append(
                f"UNROOTED_SUPPORT {cid}: evidence must reach a declared artifact "
                "or a source; tasks, conclusions, and dependencies alone are not evidence"
            )
        seen = {cid}
        pending = list(graph.get(cid, ()))
        while pending:
            ref = pending.pop()
            if ref in seen:
                continue
            seen.add(ref)
            category, obj = registry[ref]
            if category in {"claims", "entities.results"} and ref not in rooted:
                errors.append(
                    f"UNROOTED_SUPPORT {cid} -> {ref}: intermediate claim/result "
                    "has no evidence root"
                )
            if category == "claims":
                status = obj["status"]
                stat_status = obj.get("statistical_validation", {}).get("status")
                if status in BLOCKED_CONCLUSION_STATUSES or stat_status == "INVALID":
                    errors.append(
                        f"UNSUPPORTED_DEPENDENCY {cid} -> {ref}: "
                        f"claim status={status}, statistical status={stat_status}"
                    )
            pending.extend(graph.get(ref, ()))
    return errors


def semantic_validate(data):
    errors = []
    warnings = []

    registry, duplicates = collect_entities(data)
    errors.extend(duplicates)

    entities = data.get("entities", {}) or {}
    claims = data.get("claims", []) or []

    category_ids = {}
    for category, items in entities.items():
        if isinstance(items, list):
            category_ids[category] = {
                x.get("id") for x in items
                if isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"]
            }
        else:
            category_ids[category] = set()

    conclusion_ids = category_ids.get("conclusions", set())
    task_ids = category_ids.get("tasks", set())
    result_ids = category_ids.get("results", set())
    novelty_ids = category_ids.get("novelty", set())
    defended_ids = category_ids.get("defended_propositions", set())
    source_ids = category_ids.get("sources", set())

    # Evidence may be any declared non-conclusion scientific artifact:
    # results, experiments, evidence objects, or claims.
    evidence_target_ids = (
        category_ids.get("results", set())
        | category_ids.get("experiments", set())
        | category_ids.get("evidence", set())
        | source_ids
    )

    # Validate result-level evidence links
    for res in entities.get("results", []) or []:
        rid = res.get("id", "<unknown-result>")
        for ref in res.get("evidence", []) or []:
            if ref not in registry:
                errors.append(
                    f"BROKEN_REF {rid}.evidence -> {ref}: target does not exist"
                )

    # Claim checks
    for claim in claims:
        cid = claim.get("id", "<unknown-claim>")
        status = claim.get("status")
        allowed = claim.get("allowed_in_conclusions")
        evidence = claim.get("evidence", []) or []
        sources = claim.get("sources", []) or []
        supports = claim.get("supports", []) or []
        depends_on = claim.get("depends_on", []) or []

        for field, declared in (
            ("type", data["claim_types"]),
            ("status", data["statuses"]),
        ):
            if claim[field] not in declared:
                errors.append(f"UNDECLARED_VALUE {cid}.{field}: {claim[field]}")
        if claim["evidence_level"] == "NOT_APPLICABLE":
            if not any(note.strip() for note in claim.get("notes", [])):
                errors.append(
                    f"EVIDENCE_LEVEL_REASON {cid}: NOT_APPLICABLE requires an explanation in notes"
                )

        # Evidence references
        for ref in evidence:
            if ref not in registry:
                errors.append(
                    f"BROKEN_REF {cid}.evidence -> {ref}: target does not exist"
                )
            elif ref not in evidence_target_ids and registry[ref][0] != "claims":
                warnings.append(
                    f"UNUSUAL_EVIDENCE_REF {cid}.evidence -> {ref}: "
                    f"target category is {registry[ref][0]}"
                )

        # Source references:
        # If entities.sources exists and is non-empty, require resolution.
        if source_ids:
            for ref in sources:
                if ref not in source_ids:
                    errors.append(
                        f"BROKEN_REF {cid}.sources -> {ref}: source is not declared"
                    )
        else:
            for ref in sources:
                warnings.append(
                    f"UNVERIFIED_SOURCE {cid}.sources -> {ref}: no non-empty source catalog; "
                    "existence and content have not been checked"
                )

        # Typed references
        typed_refs = [
            ("task_ids", claim.get("task_ids", []) or [], task_ids),
            ("result_ids", claim.get("result_ids", []) or [], result_ids),
            ("novelty_ids", claim.get("novelty_ids", []) or [], novelty_ids),
            (
                "defended_proposition_ids",
                claim.get("defended_proposition_ids", []) or [],
                defended_ids,
            ),
        ]
        for field, refs, allowed_ids in typed_refs:
            for ref in refs:
                if ref not in allowed_ids:
                    errors.append(
                        f"BROKEN_REF {cid}.{field} -> {ref}: "
                        f"target is missing from expected entity class"
                    )

        # Generic dependency refs
        for ref in depends_on:
            if ref not in registry:
                errors.append(
                    f"BROKEN_REF {cid}.depends_on -> {ref}: target does not exist"
                )

        # supports must currently resolve to conclusions or novelty entities
        valid_support_targets = conclusion_ids | novelty_ids | defended_ids
        for ref in supports:
            if ref not in valid_support_targets:
                errors.append(
                    f"BROKEN_REF {cid}.supports -> {ref}: "
                    f"target must be a declared conclusion, novelty item, "
                    f"or defended proposition"
                )

        # A supported or conclusion-eligible claim must have evidence or sources.
        if (status == "SUPPORTED" or allowed is True) and not evidence and not sources:
            errors.append(
                f"UNSUPPORTED_STRUCTURE {cid}: supported or conclusion-eligible claim requires "
                f"at least one evidence or source reference"
            )

        # Hard prohibition for unsupported claims in conclusions.
        if status in BLOCKED_CONCLUSION_STATUSES:
            if allowed is True:
                errors.append(
                    f"CONCLUSION_PROHIBITION {cid}: status {status} "
                    f"requires allowed_in_conclusions=false"
                )
            bad_targets = [x for x in supports if x in conclusion_ids]
            if bad_targets:
                errors.append(
                    f"CONCLUSION_PROHIBITION {cid}: status {status} "
                    f"must not support conclusions {bad_targets}"
                )

        # Partial claims can enter conclusions only with qualification.
        if status == "PARTIALLY_SUPPORTED" and allowed is True:
            if not claim.get("limitations"):
                warnings.append(
                    f"QUALIFICATION_REQUIRED {cid}: partially supported claim "
                    f"is allowed in conclusions but has no limitations"
                )

        # If allowed in conclusions, it must not be a blocked status.
        if allowed is True and status not in ELIGIBLE_CONCLUSION_STATUSES:
            errors.append(
                f"CONCLUSION_PROHIBITION {cid}: allowed_in_conclusions=true "
                f"is incompatible with status {status}"
            )

        # Statistical validation affects claim safety.
        stat = claim.get("statistical_validation")
        if isinstance(stat, dict):
            stat_status = stat.get("status")
            declared = data.get("statistical_validation_statuses")
            if declared is not None and stat_status not in declared:
                errors.append(
                    f"UNDECLARED_VALUE {cid}.statistical_validation.status: {stat_status}"
                )
            if stat_status == "INVALID" and status == "SUPPORTED":
                errors.append(
                    f"STATISTICAL_CONFLICT {cid}: claim is SUPPORTED while "
                    f"statistical_validation.status=INVALID"
                )
            if stat_status == "INVALID" and allowed is True:
                errors.append(
                    f"STATISTICAL_CONFLICT {cid}: statistically invalid claim "
                    f"cannot be allowed in conclusions"
                )
        if claim["evidence_level"] == "E4" and (
            not isinstance(stat, dict) or stat.get("status") in {"PENDING", "PARTIAL"}
        ):
            warnings.append(
                f"STATISTICAL_REVIEW_PENDING {cid}: E4 requires completed statistical review"
            )

    for novelty in entities.get("novelty", []):
        if novelty["status"] not in data["statuses"]:
            errors.append(
                f"UNDECLARED_VALUE {novelty['id']}.status: {novelty['status']}"
            )

    # Duplicate IDs make graph identity ambiguous; report them before graph checks.
    if not duplicates:
        errors.extend(graph_validate(registry, claims, source_ids))

    # Every conclusion must have at least one eligible supporting claim.
    support_map = {conclusion_id: [] for conclusion_id in conclusion_ids}
    for claim in claims:
        cid = claim.get("id")
        status = claim.get("status")
        allowed = claim.get("allowed_in_conclusions")
        for target in claim.get("supports", []) or []:
            if target in conclusion_ids and status in ELIGIBLE_CONCLUSION_STATUSES and allowed is True:
                support_map[target].append(cid)

    for conclusion_id, supporters in sorted(support_map.items()):
        if not supporters:
            errors.append(
                f"ORPHAN_CONCLUSION {conclusion_id}: no eligible supporting claim"
            )

    return errors, warnings


def emit_report(report, as_json):
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    print("claims.yaml validation")
    print(f"Claims: {report['claims']}")
    print(f"Errors: {len(report['errors'])}")
    print(f"Warnings: {len(report['warnings'])}")
    for item in report["errors"]:
        print(f"ERROR: {item}")
    for item in report["warnings"]:
        print(f"WARNING: {item}")
    if report["valid"]:
        print("VALID: registry passed structural and semantic validation.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "claims",
        nargs="?",
        default="claims.yaml",
        help="Path to claims.yaml",
    )
    parser.add_argument(
        "--schema",
        default="schemas/claims.schema.json",
        help="Path to JSON Schema",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON report",
    )
    args = parser.parse_args()

    claims_path = Path(args.claims)
    schema_path = Path(args.schema)

    try:
        data = load_yaml(claims_path)
        schema = load_json(schema_path)
        Draft202012Validator.check_schema(schema)
    except (OSError, UnicodeError, yaml.YAMLError, ValueError, SchemaError) as exc:
        emit_report({
            "valid": False, "errors": [f"LOAD_ERROR: {exc}"],
            "warnings": [], "claims": 0,
        }, args.json)
        return 2

    schema_errors = schema_validate(data, schema)
    semantic_errors, warnings = ([], []) if schema_errors else semantic_validate(data)
    errors = schema_errors + semantic_errors

    report = {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "claims": len(data["claims"]) if isinstance(data, dict) and isinstance(data.get("claims"), list) else 0,
    }

    emit_report(report, args.json)

    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
