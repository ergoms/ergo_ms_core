"""Локальные копии конфигурации для рабочих узлов Docker Swarm."""

import tempfile
from pathlib import Path

import yaml

from env_file_loader import load_project_env, parse_env_file
from project_layout import cache_dir, ensure_dir


def write_private_config(path: Path, content: str) -> None:
    """Создаёт файл с правами владельца и атомарно заменяет старую копию."""
    file = tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf-8')
    tmp = Path(file.name)
    try:
        with file:
            file.write(content)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _quote_env(value: str) -> str:
    text = str(value).replace('\r', '').replace('\n', '')
    escaped = text.replace('\\', '\\\\').replace('"', '\\"')
    return f'"{escaped}"'


_LOOPBACK_PROXY_KEYS = (
    'HTTP_PROXY',
    'HTTPS_PROXY',
    'ALL_PROXY',
    'http_proxy',
    'https_proxy',
    'all_proxy',
)


def _drop_loopback_proxies(env: dict[str, str]) -> None:
    """Прокси на 127.0.0.1 есть только на этой машине. На узле Chrome из-за него сразу падает."""
    for key in _LOOPBACK_PROXY_KEYS:
        value = str(env.get(key) or '')
        if '127.0.0.1' in value or 'localhost' in value:
            env.pop(key, None)


def _rewrite_local_hosts(node: object, manager_host: str) -> None:
    """127.0.0.1 в databases.yaml — эта машина. На узле это уже не она."""
    if not isinstance(node, dict):
        return
    host = str(node.get('host') or '').strip()
    if host in {'127.0.0.1', 'localhost'}:
        node['host'] = manager_host
    for value in node.values():
        if isinstance(value, dict):
            _rewrite_local_hosts(value, manager_host)


def prepare_worker_files(root: Path, manager_host: str) -> tuple[Path, Path]:
    """Копии .env и databases.yaml в кэше. Swarm раздаёт их воркерам как config."""
    folder = ensure_dir(cache_dir(root) / 'swarm-config')
    merged = load_project_env(root)
    _drop_loopback_proxies(merged)
    modules = root / 'modules'
    if modules.is_dir():
        for path in sorted(modules.glob('*/.env')):
            merged.update(parse_env_file(path))
    dotenv = folder / 'dotenv'
    lines = [f'{key}={_quote_env(value)}' for key, value in sorted(merged.items())]
    write_private_config(dotenv, '\n'.join(lines) + '\n')
    databases_src = root / 'databases.yaml'
    databases = folder / 'databases.yaml'
    raw = databases_src.read_text(encoding='utf-8') if databases_src.is_file() else '{}'
    parsed = yaml.safe_load(raw) or {}
    if isinstance(parsed, dict):
        _rewrite_local_hosts(parsed, manager_host)
        raw = yaml.safe_dump(parsed, allow_unicode=True, sort_keys=False)
    write_private_config(databases, raw)
    return dotenv, databases
