"""Track which evidence still applies after inputs or decisions change."""

from collections import defaultdict, deque

from ._schemas import error_message, load_validator


VALIDATOR = load_validator("evidence.schema.json")
TRACE_REFERENCES = ("requirement_id", "decision_ref", "change_ref", "source_ref")


def invalidate_evidence(records: list[dict], changed_ids: set[str]) -> list[dict]:
    """Mark directly and transitively affected records as historical."""
    dependents = defaultdict(list)
    record_ids = set()
    for record in records:
        error = next(VALIDATOR.iter_errors(record), None)
        if error is not None:
            raise ValueError(f"Invalid evidence record: {error_message(error)}")
        record_id = record["id"]
        if record_id in record_ids:
            raise ValueError(f"Duplicate evidence ID: {record_id!r}")
        record_ids.add(record_id)
        dependencies = set(record["depends_on"])
        dependencies.update(record[field] for field in TRACE_REFERENCES)
        for dependency in dependencies:
            dependents[dependency].append(record_id)

    affected = set(changed_ids)
    pending = deque(changed_ids)
    while pending:
        for record_id in dependents[pending.popleft()]:
            if record_id not in affected:
                affected.add(record_id)
                pending.append(record_id)

    return [
        {**record, "current": record["current"] and record["id"] not in affected}
        for record in records
    ]
