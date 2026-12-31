"""Локальный журнал последних вызовов. Ошибка журнала не прерывает обработку."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import socket
import sqlite3

from core.deployment.project_layout import cache_dir

ROOT = Path(__file__).resolve().parents[3]


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def node_name():
    return os.getenv('ERGO_NODE_ID') or socket.gethostname()


def _token(value):
    value = str(value)
    return value if re.fullmatch(r'[\w.:-]{1,128}', value) else ''


def _path(root):
    return cache_dir(root) / 'tools' / 'journal.sqlite3'


def record(operation, status, *, module='', reason='', version='', job_id='', root=ROOT):
    data = dict(time=now(), node=node_name(), operation=_token(operation), status=_token(status),
                module=_token(module), reason=_token(reason), version=_token(version), job_id=_token(job_id))
    path = _path(root)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, timeout=0.25)
        try:
            with db:
                db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
                db.execute('INSERT INTO events(payload) VALUES (?)', [json.dumps(data)])
                db.execute('DELETE FROM events WHERE id <= last_insert_rowid() - 2000')
        finally:
            db.close()
    except (OSError, sqlite3.Error):
        return


def recent(root=ROOT):
    path = _path(root)
    if not path.is_file():
        return []
    try:
        db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=0.25)
        try:
            return [json.loads(row[0]) for row in db.execute('SELECT payload FROM events ORDER BY id DESC LIMIT 100')]
        finally:
            db.close()
    except (ValueError, sqlite3.Error):
        return []
