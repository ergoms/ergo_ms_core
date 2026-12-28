#!/usr/bin/env python3
"""
Проверка ядра ERGO MS на соответствие правилам Cursor / архитектуре.

Использование: ergoms core-rules-check

Включает:
- validate_rules_bundle: один процесс Django на изоляцию ядра,
  отчёт modules/ и схемы контрактов моста
- отчёт по modules/ не валит проверку; ядро и контракты валят
- запрет hardcoded имён модулей во всём ядре и правилах Cursor
  (весь core/, .cursor/rules/; имена — папки modules/ плюс MICROSERVICE_MODULES)
- запрет console.error в прикладном коде клиента (кроме logError.js / logger.js)
- запрет нативного <select> / b-form-select в .vue ядра
- запрет from modules. в core/api/src (дополнительный текстовый grep)
- mid-indent / ast.parse для .py в core/api/src и core/deployment/scripts
- UTF-8 BOM в .ps1 deployment с не-ASCII (Windows PowerShell 5.1)
- LF без BOM в .sh deployment (Linux shebang и source)
- сырой ModelViewSet в core/api без ObjectPermissionMixin / BaseModelViewSet / admin-маркера
- README.md и AGENTS.md у каждого установленного модуля (есть api/apps.py или client/)
- контракт logout: один POST на волну, nginx избыток → 204 (не 429)
- размер always-правил, правила на весь модуль и BEHAVIOR.md без behavior/
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
_DEPLOYMENT_DIR = _SCRIPTS_DIR.parent
PROJECT_ROOT = _DEPLOYMENT_DIR.parent.parent

if str(_DEPLOYMENT_DIR) not in sys.path:
    sys.path.insert(0, str(_DEPLOYMENT_DIR))
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
os.environ.setdefault('PYTHONIOENCODING', 'utf-8')

from cli_locale import t  # noqa: E402
from console_tags import format_console  # noqa: E402
from validate_module_references import (  # noqa: E402
    CLIENT_SRC,
    CURSOR_RULES_DIR,
    MODULES_DIR,
    check_client_cross_module_imports,
    check_client_hardcoded_module_paths,
    check_client_module_literal_registry,
    check_hardcoded_module_names,
    iter_source_files,
    relative_posix,
)
from validate_ps1_encoding import find_ps1_encoding_violations  # noqa: E402
from validate_sh_encoding import find_sh_encoding_violations  # noqa: E402
from validate_bridge_manifests import find_manifest_violations  # noqa: E402
from validate_data_boundaries import (  # noqa: E402
    find_cross_module_fk_violations,
    find_isolated_auth_fk_violations,
)
from security.checkers.object_permissions import find_raw_model_viewsets  # noqa: E402
from validate_logout_storm_guards import find_logout_storm_guard_violations  # noqa: E402
API_DIR = PROJECT_ROOT / 'core' / 'api'
CORE_API_SRC = PROJECT_ROOT / 'core' / 'api' / 'src'

CONSOLE_ERROR_ALLOWLIST = {
    CLIENT_SRC / 'js' / 'utils' / 'logError.js',
    CLIENT_SRC / 'js' / 'utils' / 'logger.js',
}

SELECT_PATTERNS = (
    re.compile(r'<\s*select\b', re.IGNORECASE),
    re.compile(r'<\s*b-form-select\b', re.IGNORECASE),
    re.compile(r'<\s*option\b', re.IGNORECASE),
)

MODULES_IMPORT_RE = re.compile(r'^\s*(from\s+modules\.|import\s+modules\.)')

def _python_executable() -> Path:
    if sys.platform == 'win32':
        candidate = PROJECT_ROOT / 'virtual_env' / 'python' / 'Scripts' / 'python.exe'
    else:
        candidate = PROJECT_ROOT / 'virtual_env' / 'python' / 'bin' / 'python'
    if candidate.is_file():
        return candidate
    return Path(sys.executable)


def bundle_failed_flags(payload: object) -> tuple[bool, bool]:
    """Ядро и контракты валят проверку. Отчёт по модулям — нет."""
    if not isinstance(payload, dict):
        raise ValueError('rules bundle is not an object')
    for key in ('core', 'bridge'):
        section = payload.get(key)
        if not isinstance(section, dict) or not isinstance(section.get('failed'), bool):
            raise ValueError(f'invalid rules bundle section: {key}')
    return payload['core']['failed'], payload['bridge']['failed']


def _bundle_payload(stdout: str) -> object:
    for line in reversed(stdout.splitlines()):
        text = line.strip()
        if text.startswith('{') and text.endswith('}'):
            return json.loads(text)
    raise ValueError('rules bundle json is missing')


def _section_text(section: object) -> str:
    if not isinstance(section, dict):
        return ''
    return str(section.get('text') or '').rstrip()


def run_bundled_django_checks() -> list[str]:
    """Один подъём Django вместо трёх отдельных команд."""
    python = _python_executable()
    result = subprocess.run(
        [str(python), '-m', 'commands', 'validate_rules_bundle'],
        cwd=str(API_DIR),
        env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONUTF8': '1'},
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    try:
        payload = _bundle_payload(result.stdout)
        core_failed, bridge_failed = bundle_failed_flags(payload)
    except ValueError:
        if result.stderr.strip():
            print(result.stderr.rstrip())
        return [t('core_rules_bundle_failed', code=result.returncode)]

    errors: list[str] = []
    print(t('core_rules_heading_isolation_core'))
    print(_section_text(payload.get('core')))
    if core_failed:
        errors.append(t('core_rules_isolation_failed', scope='core'))

    print()
    print(t('core_rules_heading_isolation_all'))
    print(_section_text(payload.get('modules')))

    print()
    print(t('core_rules_heading_bridge'))
    print(_section_text(payload.get('bridge')))
    if bridge_failed:
        errors.append(t('core_rules_bridge_failed'))
    if result.returncode and not errors:
        if result.stderr.strip():
            print(result.stderr.rstrip())
        errors.append(t('core_rules_bundle_failed', code=result.returncode))
    return errors


def check_console_error() -> list[str]:
    violations: list[str] = []
    allowed = {p.resolve() for p in CONSOLE_ERROR_ALLOWLIST}
    for path in iter_source_files(CLIENT_SRC, ('.js', '.mjs', '.ts', '.vue')):
        if path.resolve() in allowed:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        for line_no, line in enumerate(text.splitlines(), start=1):
            if 'console.error(' in line:
                rel = path.relative_to(PROJECT_ROOT)
                violations.append(
                    t('core_rules_console_error', rel=rel, line_no=line_no)
                )
    return violations


def check_native_select() -> list[str]:
    violations: list[str] = []
    for path in iter_source_files(CLIENT_SRC, '.vue'):
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        for line_no, line in enumerate(text.splitlines(), start=1):
            if any(p.search(line) for p in SELECT_PATTERNS):
                rel = path.relative_to(PROJECT_ROOT)
                violations.append(
                    t('core_rules_native_select', rel=rel, line_no=line_no)
                )
    return violations


def check_modules_imports_in_core() -> list[str]:
    violations: list[str] = []
    for path in iter_source_files(CORE_API_SRC, '.py'):
        if 'validate_module_isolation' in path.name:
            continue
        try:
            lines = path.read_text(encoding='utf-8').splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for line_no, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith('#'):
                continue
            if MODULES_IMPORT_RE.match(line):
                rel = path.relative_to(PROJECT_ROOT)
                violations.append(
                    t('core_rules_modules_import', rel=rel, line_no=line_no)
                )
    return violations


def _first_significant_line(source: str) -> str | None:
    """Первая непустая строка вне блочного docstring / комментариев в начале файла."""
    in_triple: str | None = None
    for raw in source.splitlines():
        line = raw.rstrip('\r\n')
        stripped = line.lstrip()
        if in_triple:
            if in_triple in stripped:
                in_triple = None
            continue
        if not stripped:
            continue
        if stripped.startswith('#'):
            continue
        if stripped.startswith(('"""', "'''")):
            quote = stripped[:3]
            rest = stripped[3:]
            if quote not in rest:
                in_triple = quote
            continue
        return line
    return None


def check_python_file_integrity() -> list[str]:
    """Запрет mid-function cut: mid-indent на старте файла и сломанный ast.parse."""
    violations: list[str] = []
    roots = (
        CORE_API_SRC,
        _DEPLOYMENT_DIR / 'scripts',
    )
    for root in roots:
        if not root.is_dir():
            continue
        for path in iter_source_files(root, '.py'):
            rel = relative_posix(path)
            try:
                source = path.read_text(encoding='utf-8-sig')
            except OSError as exc:
                violations.append(t('core_rules_py_read_failed', rel=rel, exc=exc))
                continue

            first = _first_significant_line(source)
            if first is not None and first[:1] in (' ', '\t'):
                violations.append(t('core_rules_py_mid_indent', rel=rel))

            try:
                ast.parse(source, filename=str(path))
            except SyntaxError as exc:
                line = exc.lineno or '?'
                violations.append(
                    t('core_rules_py_syntax_error', rel=rel, line=line, msg=exc.msg)
                )
    return violations


def check_raw_model_viewsets() -> list[str]:
    """Сырой ModelViewSet ядра без object-scope или admin-маркера."""
    return [
        t('core_rules_raw_viewset', name=name)
        for name in find_raw_model_viewsets(CORE_API_SRC)
    ]


REQUIRED_MODULE_DOC_FILES = ('README.md', 'AGENTS.md')


def _module_dir_is_installed(entry: Path) -> bool:
    """Каталог установлен, если есть регистрация API или клиент."""
    if (entry / 'api' / 'apps.py').is_file():
        return True
    client = entry / 'client'
    return client.is_dir() and any(client.iterdir())


def check_module_docs() -> tuple[list[str], list[str]]:
    """README.md и AGENTS.md обязательны у установленного модуля.

    Пустой checkout (нет ``api/apps.py`` и нет ``client/``) — skip, не ошибка.
    Имена модулей в сообщениях берутся с диска, в исходнике их нет.
    """
    violations: list[str] = []
    skipped: list[str] = []
    if not MODULES_DIR.is_dir():
        return violations, skipped
    for entry in sorted(MODULES_DIR.iterdir(), key=lambda p: p.name):
        if not entry.is_dir():
            continue
        if entry.name.startswith('.') or entry.name == '__pycache__':
            continue
        rel_dir = f'modules/{entry.name}'
        if not _module_dir_is_installed(entry):
            skipped.append(rel_dir)
            continue
        for filename in REQUIRED_MODULE_DOC_FILES:
            if not (entry / filename).is_file():
                violations.append(
                    t('core_rules_module_docs_missing', rel=f'{rel_dir}/{filename}')
                )
    return violations, skipped


ALWAYS_RULES_LIMIT = 20 * 1024
MODULE_RULE_LIMIT = 10 * 1024
BEHAVIOR_LIMIT = 15 * 1024
_WHOLE_MODULE_GLOB = re.compile(r'^modules/[^/*]+/\*\*$')


def _rule_frontmatter(text: str) -> str:
    if not text.startswith('---'):
        return ''
    parts = text.split('---', 2)
    return parts[1] if len(parts) >= 3 else ''


def _kb(size: int) -> int:
    return max(1, (size + 1023) // 1024)


def check_cursor_context_budget() -> list[str]:
    """Лимиты из writing-docs-and-rules.mdc: always, glob на весь модуль, BEHAVIOR.md."""
    errors: list[str] = []
    always_total = 0
    if CURSOR_RULES_DIR.is_dir():
        for path in sorted(CURSOR_RULES_DIR.glob('*.mdc')):
            frontmatter = _rule_frontmatter(path.read_text(encoding='utf-8'))
            if re.search(r'(?m)^alwaysApply:\s*true\s*$', frontmatter):
                always_total += path.stat().st_size
    if always_total > ALWAYS_RULES_LIMIT:
        errors.append(t(
            'core_rules_context_always',
            size=_kb(always_total),
            limit=_kb(ALWAYS_RULES_LIMIT),
        ))

    if MODULES_DIR.is_dir():
        for path in sorted(MODULES_DIR.glob('*/.cursor/rules/*.mdc')):
            frontmatter = _rule_frontmatter(path.read_text(encoding='utf-8'))
            globs = re.findall(r'(?m)^[ \t]+-[ \t]+["\']?([^"\'\n#]+)', frontmatter)
            whole = any(_WHOLE_MODULE_GLOB.match(item.strip().strip('"\'')) for item in globs)
            size = path.stat().st_size
            if whole and size > MODULE_RULE_LIMIT:
                errors.append(t(
                    'core_rules_context_module_rule',
                    rel=path.relative_to(PROJECT_ROOT),
                    size=_kb(size),
                    limit=_kb(MODULE_RULE_LIMIT),
                ))
        for behavior in sorted(MODULES_DIR.glob('*/BEHAVIOR.md')):
            if (behavior.parent / 'behavior').is_dir():
                continue
            size = behavior.stat().st_size
            if size > BEHAVIOR_LIMIT:
                errors.append(t(
                    'core_rules_context_behavior',
                    rel=behavior.relative_to(PROJECT_ROOT),
                    size=_kb(size),
                    limit=_kb(BEHAVIOR_LIMIT),
                ))
    return errors


def main() -> int:
    all_errors: list[str] = []

    def _section(key: str) -> None:
        print()
        print(t(key))

    all_errors.extend(run_bundled_django_checks())

    _section('core_rules_heading_bridge_manifests')
    manifest_violations = find_manifest_violations()
    if manifest_violations:
        all_errors.extend(manifest_violations)
        for item in manifest_violations:
            print(format_console('error', t('core_rules_bridge_manifest_error', item=item)))
    else:
        print(format_console('ok', t('core_rules_bridge_manifests_ok')))

    _section('core_rules_heading_data_boundaries')
    boundary_violations = [
        msg for _rel, msg in (
            *find_cross_module_fk_violations(),
            *find_isolated_auth_fk_violations(),
        )
    ]
    if boundary_violations:
        all_errors.extend(boundary_violations)
        for item in boundary_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_data_boundaries_ok')))

    _section('core_rules_heading_hardcoded_names')
    hardcoded_violations = check_hardcoded_module_names()
    if hardcoded_violations:
        all_errors.extend(hardcoded_violations)
        for item in hardcoded_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_hardcoded_names_ok')))

    _section('core_rules_heading_hardcoded_routes')
    module_path_violations = check_client_hardcoded_module_paths()
    if module_path_violations:
        all_errors.extend(module_path_violations)
        for item in module_path_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_hardcoded_routes_ok')))

    _section('core_rules_heading_names_add')
    registry_violations = check_client_module_literal_registry()
    if registry_violations:
        all_errors.extend(registry_violations)
        for item in registry_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_names_add_ok')))

    _section('core_rules_heading_cross_module')
    cross_module_violations = check_client_cross_module_imports()
    if cross_module_violations:
        for item in cross_module_violations:
            print(format_console('warning', item))
        print(
            format_console(
                'info',
                t('core_rules_cross_module_info', count=len(cross_module_violations)),
            )
        )
    else:
        print(format_console('ok', t('core_rules_cross_module_ok')))

    _section('core_rules_heading_console_error')
    console_violations = check_console_error()
    if console_violations:
        all_errors.extend(console_violations)
        for item in console_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_console_error_ok')))

    _section('core_rules_heading_native_select')
    select_violations = check_native_select()
    if select_violations:
        all_errors.extend(select_violations)
        for item in select_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_native_select_ok')))

    _section('core_rules_heading_object_perms')
    raw_viewset_violations = check_raw_model_viewsets()
    if raw_viewset_violations:
        all_errors.extend(raw_viewset_violations)
        for item in raw_viewset_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_object_perms_ok')))

    _section('core_rules_heading_module_docs')
    docs_violations, docs_skipped = check_module_docs()
    for rel_dir in docs_skipped:
        print(format_console('skip', t('core_rules_module_docs_skip', rel=rel_dir)))
    if docs_violations:
        all_errors.extend(docs_violations)
        for item in docs_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_module_docs_ok')))

    _section('core_rules_heading_modules_import')
    import_violations = check_modules_imports_in_core()
    if import_violations:
        all_errors.extend(import_violations)
        for item in import_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_modules_import_ok')))

    _section('core_rules_heading_py_integrity')
    py_integrity_violations = check_python_file_integrity()
    if py_integrity_violations:
        all_errors.extend(py_integrity_violations)
        for item in py_integrity_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_py_integrity_ok')))

    _section('core_rules_heading_ps1')
    ps1_violations = find_ps1_encoding_violations()
    if ps1_violations:
        for path in ps1_violations:
            rel = path.relative_to(PROJECT_ROOT)
            msg = t('core_rules_ps1_no_bom', rel=rel)
            all_errors.append(msg)
            print(format_console('error', msg))
    else:
        print(format_console('ok', t('core_rules_ps1_ok')))

    _section('core_rules_heading_sh')
    sh_violations = find_sh_encoding_violations()
    if sh_violations:
        for path, issues in sh_violations:
            rel = path.relative_to(PROJECT_ROOT)
            msg = t('core_rules_sh_issues', rel=rel, issues=', '.join(issues))
            all_errors.append(msg)
            print(format_console('error', msg))
    else:
        print(format_console('ok', t('core_rules_sh_ok')))

    _section('core_rules_heading_context_budget')
    context_violations = check_cursor_context_budget()
    if context_violations:
        all_errors.extend(context_violations)
        for item in context_violations:
            print(format_console('error', item))
    else:
        print(format_console('ok', t('core_rules_context_budget_ok')))

    _section('core_rules_heading_logout_storm')
    logout_storm_violations = find_logout_storm_guard_violations()
    if logout_storm_violations:
        for rel, marker in logout_storm_violations:
            msg = t('core_rules_logout_storm_missing', rel=rel, marker=marker)
            all_errors.append(msg)
            print(format_console('error', msg))
    else:
        print(format_console('ok', t('core_rules_logout_storm_ok')))

    if all_errors:
        print()
        print(format_console('error', t('core_rules_failed', count=len(all_errors))))
        return 1

    print()
    print(format_console('ok', t('core_rules_all_passed')))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
