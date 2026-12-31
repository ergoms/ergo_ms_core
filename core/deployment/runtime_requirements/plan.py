"""Resolve requirements against the existing portable registry, before any write."""

import os
from pathlib import Path
import sys

from file_locks import exclusive_file_lock
from lifecycle.modules.catalog import ModuleCatalog
from packages.installer import install_package, is_platform_supported
from packages.registry import discover_packages
from project_layout import cache_tmp_dir
from .catalog import TOOLS
from .phase import installing
from .manifest import RuntimeRequirementsError, _document, discover_requirements, model_entries, required_python_groups


def _queues(module):
    path = module / 'task_footprint.yaml'
    if not path.is_file():
        return set()
    return {entry['queue'] for entry in _document(path).get('tasks', []) if isinstance(entry, dict) and entry.get('queue')}


def resolve_plan(root: Path):
    packages = discover_packages(root)
    requirements = discover_requirements(root)
    tools = {}
    models = []
    for manifest in requirements:
        queues = _queues(manifest.path.parent)
        for tool in manifest.tools:
            if tool.name not in packages and tool.name != 'pg_trgm':
                raise RuntimeRequirementsError(f'{manifest.path}: неизвестный инструмент {tool.name}')
            if set(tool.queues) - queues:
                raise RuntimeRequirementsError(f'{manifest.path}: неизвестные очереди {sorted(set(tool.queues) - queues)}')
            entry = tools.setdefault(tool.name, {'name': tool.name, 'required': False, 'modules': []})
            entry['required'] |= tool.required
            entry['modules'].append(manifest.module)
            if tool.name in TOOLS:
                definition = TOOLS[tool.name]
                entry['kind'] = definition.kind
                need = {'module': manifest.module, 'required': tool.required,
                        'operations': list(tool.operations or definition.operations),
                        'languages': list(tool.languages or definition.languages),
                        'queues': sorted(tool.queues or queues)}
                entry.setdefault('consumers', []).append(need)
                for key in ('languages', 'operations', 'queues'):
                    entry[key] = sorted(set(entry.get(key, ())).union(need[key]))
    consumers = {manifest.module for manifest in requirements}
    for module_dir in ModuleCatalog.from_env(root).iter_module_dirs():
        for provider in ('huggingface', 'ollama', 'speech'):
            entries = model_entries(module_dir, provider)
            if entries and provider == 'speech':
                module_root = str(Path(__file__).resolve().parents[3])
                if module_root not in sys.path:
                    sys.path.insert(0, module_root)
                from core.shared.tools.video_models import model_path
                for item in entries:
                    try:
                        model_path(root, item['name'])
                    except ValueError as exc:
                        raise RuntimeRequirementsError(f'{module_dir}: {exc}') from exc
            if entries:
                consumers.add(module_dir.name)
            models.extend({'provider': provider, 'module': module_dir.name, **entry} for entry in entries)
    publications = [dict(module=req.module, **item) for req in requirements for item in req.publications]
    if len({item['name'] for item in publications}) != len(publications):
        raise RuntimeRequirementsError('У модели несколько источников публикации')
    return {'publications': publications, 'tools': list(tools.values()), 'models': models, 'python_groups': sorted(required_python_groups(root)),
            'modules': sorted(consumers)}


def install_required_tools(root: Path, *, include_optional=False, worker=False) -> int:
    plan = resolve_plan(root)
    from .routing import routing_plan
    routing_plan(root, plan)
    packages = discover_packages(root)
    extras = {item.strip() for item in os.getenv('ERGO_OPTIONAL_TOOLS', '').split(',') if item.strip()}
    if extras.difference(TOOLS):
        raise RuntimeRequirementsError('Неизвестный инструмент в ERGO_OPTIONAL_TOOLS')
    if os.getenv('ERGO_LLAMA_CPP_ARCHIVE'):
        extras.add('llama-cpp')
    selected = [entry for entry in plan['tools']
                if entry.get('kind') != 'database' and (not worker or entry.get('kind') != 'service')
                and (entry['required'] or include_optional or entry['name'] in extras or entry['name'] == 'libreoffice')]
    for entry in selected:
        if not is_platform_supported(packages[entry['name']]) and entry['required']:
            raise RuntimeRequirementsError(f"Инструмент {entry['name']} не поддерживает текущую ОС")
    cache_tmp_dir(root).mkdir(parents=True, exist_ok=True)
    with exclusive_file_lock(cache_tmp_dir(root) / 'runtime-tools.lock', timeout=900):
        checked = {}
        for entry in selected:
            name = entry['name']
            force = False
            if installing() and name in ('libreoffice', 'tesseract', 'llama-cpp'):
                from core.shared.tools.inventory import check
                current = check(root, name, packages[name], deep=True)
                force = current['status'] == 'incompatible'
                if name == 'llama-cpp' and os.getenv('ERGO_LLAMA_CPP_SHA256'):
                    force |= current['actual_version'] != os.environ['ERGO_LLAMA_CPP_SHA256'].lower()
            code = install_package(root, name, force=True) if force else install_package(root, name)
            if not code and name in TOOLS and installing():
                from core.shared.tools.inventory import check
                from core.shared.tools.events import record
                result = check(root, name, packages[name], deep=True)
                checked[name] = dict(version=packages[name].version, **result)
                record('prepare.' + name, result['status'], version=result['actual_version'], root=root)
                if result['status'] != 'ready':
                    print(f"{name}: {result['reason']}", file=sys.stderr)
                    code = 1
            if code:
                if entry['required']:
                    return code
                print(f'Дополнительный инструмент {name} недоступен', file=sys.stderr)
        if checked:
            from core.shared.tools.inventory import save_snapshot
            save_snapshot(root, selected, checked)
    return 0
