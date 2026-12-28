import json
from pathlib import Path
from typing import Any

from celery_balance.constants import SIGNATURE_SEPARATOR


def read_cache_payload(path: Path) -> Any | None:
    try:
        payload = path.read_bytes().partition(SIGNATURE_SEPARATOR)[0]
        return json.loads(payload.decode('utf-8'))
    except (OSError, ValueError):
        return None
