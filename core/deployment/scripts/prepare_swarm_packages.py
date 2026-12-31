"""Build the worker image once per release. No installers at worker startup."""

from pathlib import Path
import sys

DEPLOYMENT = Path(__file__).resolve().parents[1]
ROOT = DEPLOYMENT.parents[1]
sys.path[:0] = [str(ROOT), str(DEPLOYMENT)]

from runtime_requirements.phase import require_installation  # noqa: E402
from runtime_requirements.plan import install_required_tools, resolve_plan  # noqa: E402
from model_index import resolve_local_model  # noqa: E402


def main():
    require_installation()
    code = install_required_tools(ROOT, worker=True)
    if code:
        return code
    plan = resolve_plan(ROOT)
    # Speech operations need their complete local pipeline, including translation weights.
    owners = {item['module'] for item in plan['models'] if item['provider'] == 'speech'}
    for item in plan['models']:
        if not item['required'] or item['module'] not in owners:
            continue
        if item['provider'] in ('huggingface', 'speech'):
            resolve_local_model(ROOT, item['provider'], item.get('repo') or item['name'], allow_download=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
