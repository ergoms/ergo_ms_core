"""Load ErgoSkills' versioned JSON schemas."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError


SCHEMA_DIRECTORY = Path(__file__).resolve().parents[1] / "schemas" / "ergoskills"


def load_validator(filename: str) -> Draft202012Validator:
    schema = json.loads((SCHEMA_DIRECTORY / filename).read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def error_message(error: ValidationError) -> str:
    return f"{error.json_path}: {error.message}"
