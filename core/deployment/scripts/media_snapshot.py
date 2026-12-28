"""Независимая копия файлов с повторным использованием неизменившихся данных."""

from __future__ import annotations

import json
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from itertools import batched
from pathlib import Path, PureWindowsPath

from backup_snapshot import sha256_file
from cli_locale import t
from db_backup_common import BackupError, latest_snapshot_dir

INDEX = 'media.jsonl'
FILES = 'media'


def _safe_path(base: Path, rel: str) -> Path:
    path = base / rel
    if (not rel or '\\' in rel or PureWindowsPath(rel).drive or path == base
            or '..' in Path(rel).parts or Path(rel).is_absolute()
            or path.resolve() != path):
        raise BackupError(t('db_backup_media_unsafe_path'))
    return path


def _copy_file(src: Path, dest: Path, old: Path | None) -> tuple[str, int]:
    before = src.stat()
    dest.parent.mkdir(parents=True, exist_ok=True)
    linked = False
    if (old and old.is_file() and old.resolve() == old and old.stat().st_size == before.st_size
            and old.stat().st_mode == before.st_mode and old.stat().st_mtime_ns == before.st_mtime_ns):
        digest = sha256_file(src)
        if sha256_file(old) == digest and not old.samefile(src):
            try:
                os.link(old, dest)
                linked = True
            except OSError:
                pass
    if not linked:
        shutil.copy2(src, dest)
        digest = sha256_file(src)
        if sha256_file(dest) != digest:
            raise BackupError(t('db_backup_media_checksum'))
    after = src.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise BackupError(t('db_backup_media_checksum'))
    return digest, before.st_size


def _raise_walk_error(exc: OSError) -> None:
    raise exc


def _source_files(media: Path):
    for base, _, names in os.walk(media, onerror=_raise_walk_error):
        for name in names:
            path = Path(base) / name
            if not path.is_symlink() and path.is_file():
                yield path


def copy_media_tree(root: Path, snapshot: Path, media: Path, reserve_gib: int) -> dict:
    previous = latest_snapshot_dir(root)
    files = snapshot.resolve() / FILES
    files.mkdir(mode=0o700)
    index = snapshot / INDEX
    total = count = 0

    def save(path: Path) -> tuple[str, str, int]:
        rel = path.relative_to(media).as_posix()
        old = previous / FILES / rel if previous else None
        digest, size = _copy_file(path, _safe_path(files, rel), old)
        return rel, digest, size

    paths = _source_files(media)
    reserve = max(0, reserve_gib) * 1024**3
    if reserve and not (previous and (previous / INDEX).is_file()):
        required = sum(path.stat().st_size for path in _source_files(media))
        if required + reserve > shutil.disk_usage(snapshot).free:
            raise BackupError(t('db_backup_no_space'))
    with index.open('x', encoding='utf-8') as stream, ThreadPoolExecutor(max_workers=4) as pool:
        for batch in batched(paths, 256):
            if reserve and shutil.disk_usage(snapshot).free < reserve + sum(p.stat().st_size for p in batch):
                raise BackupError(t('db_backup_no_space'))
            for entry in pool.map(save, batch):
                stream.write(json.dumps(entry) + '\n')
                count += 1
                total += entry[2]
    return dict(present=True, filename=INDEX, bytes=total, file_count=count, sha256=sha256_file(index))


def check_media_tree(snapshot: Path, info: dict) -> None:
    index = snapshot / INDEX
    if index.is_symlink() or not index.is_file() or sha256_file(index) != info.get('sha256'):
        raise BackupError(t('db_backup_media_checksum'))
    files = snapshot.resolve() / FILES
    total = count = 0

    def check(line: str) -> int:
        rel, digest, size = json.loads(line)
        path = _safe_path(files, rel)
        if not path.is_file() or path.stat().st_size != size or sha256_file(path) != digest:
            raise BackupError(t('db_backup_media_checksum'))
        return size

    with index.open(encoding='utf-8') as stream, ThreadPoolExecutor(max_workers=4) as pool:
        for batch in batched(stream, 256):
            total += sum(pool.map(check, batch))
            count += len(batch)
    if count != info['file_count'] or total != info['bytes']:
        raise BackupError(t('db_backup_media_checksum'))


def restore_media_tree(snapshot: Path, media: Path) -> None:
    base = media.resolve()
    files = snapshot.resolve() / FILES
    with (snapshot / INDEX).open(encoding='utf-8') as stream:
        for line in stream:
            rel, _, _ = json.loads(line)
            dest = _safe_path(base, rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(_safe_path(files, rel), dest)
