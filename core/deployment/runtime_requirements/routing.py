"""Operations required by the entire queue and explicit administrator assignments."""

import json
import os

from env_file_loader import load_project_env
from .manifest import RuntimeRequirementsError
from .plan import resolve_plan


def routing_plan(root, plan=None):
    requirements = {}
    for entry in (plan or resolve_plan(root))['tools']:
        if entry.get('kind') not in ('program', 'resource'):
            continue
        for consumer in entry.get('consumers', []):
            if consumer['required']:
                for queue in consumer['queues']:
                    requirements.setdefault(queue, set()).update(consumer['operations'])
    value = os.getenv('ERGO_TOOL_ROUTES') or load_project_env(root).get('ERGO_TOOL_ROUTES', '')
    try:
        routes = json.loads(value or '{}')
    except ValueError as exc:
        raise RuntimeRequirementsError('ERGO_TOOL_ROUTES должен быть объектом JSON') from exc
    if not isinstance(routes, dict) or any(
        key not in requirements or not isinstance(node, str) or not node.strip() or node.strip() != node
        for key, node in routes.items()
    ):
        raise RuntimeRequirementsError('В ERGO_TOOL_ROUTES указана неизвестная очередь или пустое имя узла')
    return requirements, routes
