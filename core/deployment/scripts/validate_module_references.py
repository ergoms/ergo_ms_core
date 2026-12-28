"""Поиск прямых ссылок на модули в исходниках ядра и правилах проекта."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path

from cli_locale import t

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CLIENT_SRC = PROJECT_ROOT / 'core' / 'client' / 'src'
CORE_DIR = PROJECT_ROOT / 'core'
CURSOR_RULES_DIR = PROJECT_ROOT / '.cursor' / 'rules'
MODULES_DIR = PROJECT_ROOT / 'modules'

HARDCODED_MODULE_SCAN_SUFFIXES = (
    '.py',
    '.js',
    '.vue',
    '.scss',
    '.ts',
    '.ps1',
    '.sh',
    '.cmd',
    '.md',
    '.mdc',
    '.yaml',
    '.yml',
    '.json',
    '.toml',
    '.conf',
    '.template',
    '.txt',
    '.html',
)

HARDCODED_MODULE_SKIP_DIR_NAMES = frozenset({
    'node_modules',
    'dist',
    '__pycache__',
    '.git',
    'coverage',
    '.vite',
    'cache',
})

HARDCODED_MODULE_ALLOWLIST_SUFFIXES = (
    'validate_core_rules.py',
    'validate_module_references.py',
    'validate_module_isolation.py',
    'validate_bridge_contracts.py',
    'validate_bridge_manifests.py',
    'validate_data_boundaries.py',
    'inventory_module_data.py',
    'module_deps.py',
    'sharedGlobs.generated.js',
)

HARDCODED_MODULE_ALLOWLIST_NAME_SUFFIXES = (
    '.generated.yml',
    '.generated.yaml',
    '.generated.js',
)

HARDCODED_MODULE_ALLOWLIST_REL = {
    'core/api/commands/base.py',
    'core/client/vite.config.js',
    'core/client/src/modules/core/ModuleLoader.js',
    'core/client/src/integrations/layoutPluginRegistry.js',
    'core/deployment/lifecycle/modules/module_source.py',
}

# В Django-командах opts['workers'] задаёт число потоков. Остальной текст строки проверяем.
WORKER_COUNT_OPTION = re.compile(r"\bopts\[['\"]workers['\"]\]")

HARDCODED_MODULE_LINE_ALLOWLIST = (
    re.compile(r'modules/\*'),
    re.compile(r'modules/\$\{'),
    re.compile(r'@/modules/'),
    re.compile(r'\.\./.*modules/\*'),
    # Плейсхолдеры и префиксы пакета, не конкретный slug.
    re.compile(r'modules\.<'),
    re.compile(r"modules\.\*"),
    re.compile(r"['\"]modules\.\*"),
    re.compile(r'startswith\([\'\"]modules\.'),
    re.compile(r"replace\(['\"]modules\."),
    re.compile(r'f[\'\"]modules\.\{'),
    re.compile(r'module_source\s*='),
    re.compile(r'MODULE_SOURCE\s*='),
    # Служебные ключи YAML/JSON/рецептов, совпадающие с именами модулей workers/tasks
    re.compile(r"\.get\(['\"](?:workers|tasks)['\"]"),
    re.compile(r"['\"]tasks['\"]:\s*(?:logging|\[)"),
    re.compile(
        r"['\"]workers['\"]:\s*['\"](?:install|start|stop|restart|status)-workers['\"]"
    ),
    re.compile(r"['\"]beat['\"],\s*['\"]workers['\"]"),
    re.compile(r'RootKey\s+["\']workers["\']'),
    re.compile(r'__pycache__'),
)

# Короткие/служебные токены: ловят Celery, vscode, generic-слова.
# Для них — только quoted literals; для остальных — ещё \bname\b (в т.ч. комментарии).
AMBIGUOUS_MODULE_NAME_TOKENS = frozenset({
    'crm',
    'lms',
    'projects',
    'students',
    'tasks',
    'workers',
})

# Официальный scaffold модулей — имя допустимо в правилах/доках ядра как эталон.
PLATFORM_MODULE_DOC_ALLOWLIST = frozenset({
    'module_template',
})

CLIENT_MODULE_LITERAL_ALLOWLIST = (
    'core/client/src/modules/core/ModuleLoader.js',
    'core/client/src/modules/core/sharedGlobs.generated.js',
)

CLIENT_CROSS_MODULE_IMPORT_RE = re.compile(
    r"""(?:^|\s)(?:import\s*\(|(?:import|from)\s+)['"]@/modules/([a-z][a-z0-9_-]*)/"""
)


def iter_source_files(root: Path, suffix: str | tuple[str, ...]) -> Iterator[Path]:
    """Пропускаем служебные подкаталоги, даже если весь проект лежит внутри cache."""
    for directory, folders, files in os.walk(root):
        folders[:] = sorted(set(folders) - HARDCODED_MODULE_SKIP_DIR_NAMES)
        for name in sorted(files):
            if name.endswith(suffix):
                yield Path(directory, name)


def relative_posix(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def _is_hardcoded_module_allowlisted(path: Path) -> bool:
    rel = relative_posix(path)
    if rel in HARDCODED_MODULE_ALLOWLIST_REL:
        return True
    if any(part == 'migrations' for part in path.parts):
        return True
    if path.name in HARDCODED_MODULE_ALLOWLIST_SUFFIXES:
        return True
    name_lower = path.name.lower()
    if any(name_lower.endswith(suffix) for suffix in HARDCODED_MODULE_ALLOWLIST_NAME_SUFFIXES):
        return True
    return False


def _should_skip_hardcoded_module_path(rel: str) -> bool:
    """Пропуск тестов, обёрток служб, миграций и lock-файлов — не runtime/доки ядра."""
    if rel.startswith('core/deployment/tests/') or '/lib/test/' in rel:
        return True
    if rel.startswith('core/deployment/wrappers/'):
        return True
    if '/migrations/' in rel:
        return True
    if rel.endswith(('.lock', 'package-lock.json', 'poetry.lock')):
        return True
    return False


def _parse_module_name_csv(raw: str) -> list[str]:
    names: list[str] = []
    for part in (raw or '').split(','):
        name = part.strip()
        if re.fullmatch(r'[a-z][a-z0-9_]*', name):
            names.append(name)
    return names


def _env_assignment_value(path: Path, key: str) -> str:
    """Читает одно присваивание KEY= из файла env, без остальных строк."""
    if not path.is_file():
        return ''
    prefix = f'{key}='
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except (OSError, UnicodeDecodeError):
        return ''
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if not stripped.startswith(prefix):
            continue
        return stripped[len(prefix):].strip().strip('"').strip("'")
    return ''


def load_installed_module_names() -> list[str]:
    names: set[str] = set()
    if MODULES_DIR.is_dir():
        for entry in MODULES_DIR.iterdir():
            if not entry.is_dir():
                continue
            if entry.name.startswith('.') or entry.name == '__pycache__':
                continue
            if not re.fullmatch(r'[a-z][a-z0-9_]*', entry.name):
                continue
            names.add(entry.name)
    names.update(_parse_module_name_csv(os.environ.get('MICROSERVICE_MODULES', '')))
    names.update(
        _parse_module_name_csv(
            _env_assignment_value(PROJECT_ROOT / 'env' / 'modules.env', 'MICROSERVICE_MODULES')
        )
    )
    return sorted(names)


def check_hardcoded_module_names() -> list[str]:
    """Запрет имён установленных модулей во всём ядре и правилах Cursor.

    Область: весь ``core/`` и ``.cursor/rules/``.
    Quoted literals ('name' / "name") — для всех установленных модулей.
    Word-boundary name — для недвусмысленных имён (не AMBIGUOUS_MODULE_NAME_TOKENS).
    Комментарии (#, //, /* */, JSDoc *), docstring и markdown не исключаются.
    """
    module_names = load_installed_module_names()
    if not module_names:
        return []

    scannable_names = [
        name
        for name in module_names
        if name not in PLATFORM_MODULE_DOC_ALLOWLIST
    ]
    if not scannable_names:
        return []

    quoted_pattern = re.compile(
        r"(['\"])(" + "|".join(re.escape(name) for name in scannable_names) + r")\1"
    )
    distinctive = [
        name for name in scannable_names if name not in AMBIGUOUS_MODULE_NAME_TOKENS
    ]
    word_pattern = None
    if distinctive:
        word_pattern = re.compile(
            r'\b('
            + '|'.join(
                re.escape(name) for name in sorted(distinctive, key=len, reverse=True)
            )
            + r')\b'
        )
    scan_roots = [
        CORE_DIR,
        CURSOR_RULES_DIR,
    ]
    violations: list[str] = []
    seen: set[str] = set()

    for root in scan_roots:
        if not root.exists():
            continue
        if root.is_file():
            candidates = [root]
        else:
            candidates = iter_source_files(root, HARDCODED_MODULE_SCAN_SUFFIXES)

        for path in candidates:
            try:
                rel = relative_posix(path)
            except ValueError:
                continue
            if rel in seen:
                continue
            seen.add(rel)
            if _is_hardcoded_module_allowlisted(path):
                continue
            if _should_skip_hardcoded_module_path(rel):
                continue
            try:
                lines = path.read_text(encoding='utf-8').splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            for line_no, line in enumerate(lines, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                if any(pattern.search(line) for pattern in HARDCODED_MODULE_LINE_ALLOWLIST):
                    continue
                if '/management/commands/' in rel and path.suffix == '.py':
                    line = WORKER_COUNT_OPTION.sub('', line)
                match = quoted_pattern.search(line)
                name = match.group(2) if match else None
                if name is None and word_pattern is not None:
                    word_match = word_pattern.search(line)
                    if word_match:
                        name = word_match.group(1)
                if name:
                    violations.append(
                        t(
                            'core_rules_hardcoded_module_name',
                            rel=rel,
                            line_no=line_no,
                            name=name,
                        )
                    )
    return violations


def check_client_cross_module_imports() -> list[str]:
    """Запрет import из @/modules/<чужой модуль>/ в client коде модулей."""
    violations: list[str] = []
    if not MODULES_DIR.is_dir():
        return violations

    for mod_dir in MODULES_DIR.iterdir():
        client_root = mod_dir / 'client'
        if not client_root.is_dir():
            continue
        owner = mod_dir.name
        for path in iter_source_files(client_root, ('.js', '.vue', '.ts')):
            rel = relative_posix(path)
            try:
                lines = path.read_text(encoding='utf-8').splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            for line_no, line in enumerate(lines, start=1):
                stripped = line.strip()
                if not stripped or stripped.startswith('//') or stripped.startswith('*'):
                    continue
                for match in CLIENT_CROSS_MODULE_IMPORT_RE.finditer(line):
                    target = match.group(1)
                    if target == owner:
                        continue
                    violations.append(
                        t(
                            'core_rules_cross_module_import',
                            rel=rel,
                            line_no=line_no,
                            target=target,
                        )
                    )
    return violations


def check_client_hardcoded_module_paths() -> list[str]:
    """Запрет захардкоженных URL-путей модулей в ядре клиента.

    Ядро не должно знать маршруты установленных модулей: такие связи
    регистрируются модулем через ModuleBridge (session.scope_entry_routes,
    session_scope.module_context, layout.plugin_registry).
    """
    module_names = load_installed_module_names()
    if not module_names:
        return []

    path_pattern = re.compile(
        r"""['"`]/(""" + "|".join(re.escape(name) for name in module_names) + r""")(?=/|['"`])"""
    )
    violations: list[str] = []
    for path in iter_source_files(CLIENT_SRC, ('.js', '.vue', '.ts')):
        rel = relative_posix(path)
        if rel in CLIENT_MODULE_LITERAL_ALLOWLIST:
            continue
        try:
            lines = path.read_text(encoding='utf-8').splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for line_no, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            match = path_pattern.search(line)
            if match:
                violations.append(
                    t(
                        'core_rules_hardcoded_module_route',
                        rel=rel,
                        line_no=line_no,
                        name=match.group(1),
                    )
                )
    return violations


def check_client_module_literal_registry() -> list[str]:
    module_names = load_installed_module_names()
    if not module_names:
        return []

    pattern = re.compile(
        r"names\.add\(\s*(['\"])(" + "|".join(re.escape(name) for name in module_names) + r")\1\s*\)"
    )
    violations: list[str] = []
    for path in iter_source_files(CLIENT_SRC, '.js'):
        rel = relative_posix(path)
        if rel in CLIENT_MODULE_LITERAL_ALLOWLIST:
            continue
        if 'layoutPluginRegistry' in rel or 'ModuleLoader' in rel:
            continue
        try:
            lines = path.read_text(encoding='utf-8').splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for line_no, line in enumerate(lines, start=1):
            match = pattern.search(line)
            if match:
                violations.append(
                    t(
                        'core_rules_names_add',
                        rel=rel,
                        line_no=line_no,
                        name=match.group(2),
                    )
                )
    return violations
