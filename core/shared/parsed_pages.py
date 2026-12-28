"""Страницы парсера в PostgreSQL. Новые тела сжимаем Zstandard.

Пароль подключения в журнал не пишется. Таблицу создаёт миграция ядра.
"""

from __future__ import annotations

import threading
from pathlib import Path

from core.shared.page_codec import HEADER_SIZE, decode_page, decoded_size, encode_page

_BINARY = (
    b'Rar!',
    b'PK\x03\x04',
    b'PK\x05\x06',
    b'PK\x07\x08',
    b'%PDF',
    b'\x1f\x8b',
    b'7z\xbc\xaf\x27\x1c',
    b'\x89PNG',
)
_local = threading.local()


def is_page_body(data: bytes) -> bool:
    """Текст страницы, а не архив или документ, которому случайно дали имя .html."""
    if not data:
        return False
    head = data[:16]
    if head.startswith(_BINARY):
        return False
    return b'\x00' not in data[:8192]


def upsert_page(path: str, body: bytes, *, overwrite: bool = True) -> None:
    sql = (
        'INSERT INTO core_parsed_page (path, body) VALUES (%s, %s) '
        'ON CONFLICT (path) DO UPDATE SET body = EXCLUDED.body'
        if overwrite
        else
        'INSERT INTO core_parsed_page (path, body) VALUES (%s, %s) '
        'ON CONFLICT (path) DO NOTHING'
    )
    with _connection().cursor() as cursor:
        cursor.execute(sql, (path, encode_page(body)))


def fetch_page(path: str) -> bytes | None:
    with _connection().cursor(binary=True) as cursor:
        cursor.execute('SELECT body FROM core_parsed_page WHERE path = %s', (path,))
        row = cursor.fetchone()
    if row is None or row[0] is None:
        return None
    return decode_page(bytes(row[0]))


def page_size(path: str) -> int | None:
    with _connection().cursor() as cursor:
        cursor.execute(
            'SELECT substring(body FROM 1 FOR %s), octet_length(body) '
            'FROM core_parsed_page WHERE path = %s',
            (HEADER_SIZE, path),
        )
        row = cursor.fetchone()
    if row is None or row[0] is None:
        return None
    return decoded_size(bytes(row[0]), int(row[1]))


def delete_page(path: str) -> bool:
    with _connection().cursor() as cursor:
        cursor.execute('DELETE FROM core_parsed_page WHERE path = %s', (path,))
        return cursor.rowcount > 0


def _connection():
    conn = getattr(_local, 'conn', None)
    if conn is not None and not conn.closed:
        return conn
    import psycopg

    conf = _database()
    conn = psycopg.connect(
        host=conf['host'],
        port=int(conf['port']),
        user=conf['user'],
        password=conf['password'],
        dbname=conf['name'],
        connect_timeout=10,
        autocommit=True,
    )
    # Таблицы ядра лежат в схеме core, public в search_path нет.
    with conn.cursor() as cursor:
        cursor.execute('SET search_path TO core')
    _local.conn = conn
    return conn


def _database() -> dict[str, str]:
    from core.shared.media_zones import project_root

    path = project_root() / 'databases.yaml'
    conf: dict[str, str] = {}
    in_default = False
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('  default:'):
            in_default = True
            continue
        if in_default and line.startswith('  ') and not line.startswith('    '):
            break
        if not in_default:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith('#') or ':' not in stripped:
            continue
        key, value = stripped.split(':', 1)
        conf[key.strip()] = value.strip().strip('"').strip("'")
    missing = [key for key in ('host', 'port', 'user', 'password', 'name') if not conf.get(key)]
    if missing:
        raise RuntimeError('В databases.yaml у default нет полей: ' + ', '.join(missing))
    return conf


def project_cache_dir() -> Path:
    from core.shared.media_zones import project_root

    return project_root() / 'virtual_env' / 'cache'
