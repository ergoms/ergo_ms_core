"""Read-only inventory shared by deployment, Celery and the console."""

from functools import lru_cache
import json
import os

import re
import subprocess
import sys
import time
import tempfile

from .events import ROOT, node_name, now, recent

# Deployment also has a standalone entry point whose imports are relative to this directory.
_DEPLOYMENT = str(ROOT / 'core/deployment')
if _DEPLOYMENT not in sys.path:
    sys.path.insert(0, _DEPLOYMENT)

from packages.installer import is_installed, is_platform_supported, marker_relative  # noqa: E402
from packages.registry import discover_packages  # noqa: E402
from project_layout import cache_dir, package_dir  # noqa: E402
from runtime_requirements.catalog import TOOLS  # noqa: E402
from runtime_requirements.plan import resolve_plan  # noqa: E402


@lru_cache(maxsize=48)
def _version(root, name, stamp, interval):
    if name == 'silero-models':
        head = package_dir(root, name) / '.git' / 'HEAD'
        if head.is_file():
            ref = head.read_text().strip()
            if re.fullmatch('ref: refs/heads/[a-zA-Z0-9_-]+', ref):
                ref = (head.parent / ref[5:]).read_text().strip()
            return ref if re.fullmatch('[a-f0-9]{40}', ref) else ''
        return ''
    if name == 'llama-cpp':
        from .gguf import probe
        probe(package_dir(root, name))
        return ''
    if name == 'libreoffice':
        from .documents import probe
        return probe(root)
    if name == 'chrome-for-testing':
        from .browser import probe
        return probe(root)
    if name == 'tesseract':
        from .ocr import probe
        return probe(root)
    if name == 'ffmpeg':
        from .video import check_ffmpeg
        return check_ffmpeg(root)
    if name == 'ollama':
        binary = package_dir(root, name) / ('ollama.exe' if os.name == 'nt' else 'ollama')
        result = subprocess.run([str(binary), '--version'], stdin=subprocess.DEVNULL, capture_output=True,
                                timeout=6, check=True, text=True, errors='replace')
        match = re.search(r'\b\d+\.\d+\.\d+\b', result.stdout + result.stderr)
        if not match:
            raise RuntimeError('version_unknown')
        return match[0]
    return ''


def check(root, name, spec, *, deep=False):
    result = dict(installed=False, supported=True, status='unknown', actual_version='', reason='')
    if TOOLS[name].kind == 'database':
        result['reason'] = 'Нужна проверка подключения к PostgreSQL'
        return result
    if not spec or not is_platform_supported(spec):
        return dict(result, supported=False, status='unsupported', reason='Нет поставки для этой платформы')
    if not is_installed(root, spec):
        reasons = {'tesseract': 'Нужны Tesseract и словари rus, eng',
                   'ffmpeg': 'Нужны оба файла FFmpeg и FFprobe',
                   'chrome-for-testing': 'Нужны Chrome и ChromeDriver'}
        return dict(result, status='missing', reason=reasons.get(name, 'Не найдены обязательные файлы'))
    result['installed'] = True
    folder = package_dir(root, spec.dest)
    try:
        version = ''
        if deep:
            stamp = (folder / (marker_relative(spec) or '')).stat().st_mtime_ns
            version = _version(root, name, stamp, int(time.monotonic() // 60))
        if not version and (folder / 'VERSION').is_file():
            with (folder / 'VERSION').open(encoding='utf-8') as stream:
                raw = stream.read(96).strip()
            if re.fullmatch(r'[\w.-]+', raw):
                version = raw
        if name in ('libreoffice', 'tesseract', 'silero-models') and spec.version and version and not (
            version == spec.version or version.startswith(spec.version + '.')
        ):
            return dict(result, status='incompatible', actual_version=version, reason='Версия отличается от поставки ядра')
        result.update(status='ready', actual_version=version)
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        result.update(status='incompatible', reason='Не пройдена проверка запуска, версии или ресурсов')
    return result


def inspect_plan(root, plan, *, full=False, deep=True):
    packages = discover_packages(root)
    names = TOOLS if full else [item['name'] for item in plan['tools'] if item['name'] in TOOLS]
    return {name: check(root, name, packages.get(name), deep=deep) for name in names}


def local_operations(root=ROOT, *, states=None):
    if states is None:
        states = inspect_plan(root, {}, full=True)
    operations = [op for name, state in states.items() if state['status'] == 'ready' for op in TOOLS[name].operations]
    if 'ocr.tessdata' not in operations:
        from .ocr import tessdata
        try:
            tessdata(root=root)
            operations.append('ocr.tessdata')
        except (RuntimeError, OSError):
            pass
    return tuple(operations)


def overview():
    plan = resolve_plan(ROOT)
    packages = discover_packages(ROOT)
    states = inspect_plan(ROOT, plan, full=True)
    requested = {entry['name']: entry for entry in plan['tools']}
    rows = []
    for name, definition in TOOLS.items():
        spec = packages.get(name)
        entry = requested.get(name, {})
        rows.append(dict(name=name, version=(spec.version or '') if spec else '', kind=definition.kind,
                         operations=list(definition.operations), modules=entry.get('modules', []),
                         required=entry.get('required', False), **states[name]))
    modules = [dict(name=m, tools=[r['name'] for r in rows if m in r['modules']]) for m in plan['modules']]
    stamp = now()
    missing = [row['name'] for row in rows if row['required'] and row['status'] not in ('ready', 'unknown')]
    nodes = [dict(name=node_name(), checked_at=stamp, operations=list(local_operations(states=states)),
                  status='missing' if missing else 'ready', reason=', '.join(missing))]
    from celery_balance.settings import load_settings
    settings = load_settings(ROOT)
    if settings.cluster_enabled:
        from celery_balance.cluster import connect, list_views
        client = connect(ROOT)
        if client:
            nodes.extend(dict(name=view.node_id, checked_at=view.tools_checked_at, operations=list(view.operations),
                              status='ready' if view.tools_checked_at else 'unknown', reason='')
                         for view in list_views(client) if view.node_id != nodes[0]['name'])
    return dict(packages=rows, modules=modules, nodes=nodes, checked_at=stamp, events=recent())


def save_snapshot(root, selected, states):
    """Only the release process writes a snapshot. Runtime always checks the installed files."""
    from core.shared.system_version import get_system_version
    directory = cache_dir(root) / 'tools'
    directory.mkdir(parents=True, exist_ok=True)
    data = dict(system_version=get_system_version(), node=node_name(), checked_at=now(),
                tools=[dict(item, **states[item['name']]) for item in selected if item['name'] in states])
    with tempfile.NamedTemporaryFile('w', dir=directory, encoding='utf-8', delete=False) as handle:
        json.dump(data, handle, ensure_ascii=False)
    os.replace(handle.name, directory / 'snapshot.json')
