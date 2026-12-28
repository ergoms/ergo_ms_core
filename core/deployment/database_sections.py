"""Чтение настроек БД на ранних этапах установки без зависимости от PyYAML."""

from pathlib import Path


def parse_database_section(text: str, section: str) -> dict[str, str]:
    """Минимальный разбор секции databases.yaml без PyYAML."""
    lines = text.splitlines()
    in_databases = False
    in_section = False
    section_indent = -1
    result: dict[str, str] = {}
    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        indent = len(raw) - len(raw.lstrip(' '))
        stripped = raw.strip()
        if stripped == 'databases:':
            in_databases = True
            in_section = False
            continue
        if not in_databases:
            continue
        if indent == 2 and stripped.endswith(':'):
            name = stripped[:-1].strip()
            in_section = name == section
            section_indent = indent
            continue
        if in_section and indent > section_indent and ':' in stripped:
            key, _, value = stripped.partition(':')
            value = value.strip().strip('"').strip("'")
            result[key.strip()] = value
        elif in_section and indent <= section_indent and stripped.endswith(':'):
            break
    return result


def load_database_section(root: Path, section: str) -> dict[str, str]:
    path = root / 'databases.yaml'
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return {}
    return parse_database_section(text, section)


def load_redis_password(root: Path) -> str:
    return load_database_section(root, 'redis').get('password', '').strip()
