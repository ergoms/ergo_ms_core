"""Публикация целого снимка и проверка контрольных сумм секций."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import uuid
from contextlib import contextmanager
from pathlib import Path

from cli_locale import t
from db_backup_common import MANIFEST_NAME, BackupError, dump_filename
from project_layout import backups_dir


@contextmanager
def backup_lock(root: Path):
    base = backups_dir(root)
    base.mkdir(parents=True, exist_ok=True)
    with (base / '.db-backup.lock').open('a+b') as handle:
        try:
            if os.name == 'nt':
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise BackupError(t('db_backup_busy')) from exc
        yield base


@contextmanager
def staging_directory(base: Path, stamp: str):
    # После SIGKILL остаётся только служебный каталог. Блокировка уже взята.
    for path in base.iterdir():
        if (re.fullmatch(r'\.db-backup-[a-f0-9]{32}\.partial', path.name)
                and not path.is_symlink() and path.is_dir()):
            shutil.rmtree(path)
    target = base / stamp
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    stage = base / f'.db-backup-{uuid.uuid4().hex}.partial'
    stage.mkdir(mode=0o700)
    try:
        yield stage
        if not (stage / MANIFEST_NAME).is_file():
            raise BackupError(t('db_backup_snapshot_invalid', path=str(stage)))
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def sha256_file(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def section_info(path: Path) -> dict:
    if path.is_file():
        return {'bytes': path.stat().st_size, 'sha256': sha256_file(path)}
    checksum = hashlib.sha256()
    size = 0
    for part in sorted(path.iterdir()):
        if not part.is_file() or part.is_symlink():
            raise BackupError(t('db_backup_checksum'))
        size += part.stat().st_size
        checksum.update(f'{part.name}\0{sha256_file(part)}\n'.encode())
    return {'bytes': size, 'sha256': checksum.hexdigest()}


def check_section(snapshot: Path, item: dict) -> None:
    filename = item.get('filename') or dump_filename(item['alias'], item.get('engine', ''))
    path = snapshot / filename
    if (path.parent != snapshot or path.is_symlink() or filename != path.name
            or not (path.is_file() or (path / 'toc.dat').is_file())):
        raise BackupError(t('db_backup_dump_missing', path=str(path)))
    if 'sha256' in item and section_info(path)['sha256'] != item['sha256']:
        raise BackupError(t('db_backup_checksum'))
