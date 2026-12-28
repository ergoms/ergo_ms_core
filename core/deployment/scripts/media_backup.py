"""Архив каталога файлов рядом со снимком SQL. Не знает модулей."""

from __future__ import annotations

import tarfile
from pathlib import Path
from typing import Any

from backup_snapshot import sha256_file
from cli_locale import t
from db_backup_common import BackupError
from deployment_env import read_env
from media_snapshot import INDEX, check_media_tree, copy_media_tree, restore_media_tree

MEDIA_ARCHIVE = 'media.tar.gz'


def resolve_media_dir(root: Path) -> Path:
    raw = (read_env('MEDIA_STORAGE_PATH', '') or '').strip()
    if raw:
        return Path(raw)
    return root / 'media'


def archive_media(root: Path, snapshot: Path, *, reserve_gib: int = 0) -> dict[str, Any]:
    media = resolve_media_dir(root)
    if not media.is_dir():
        return {'present': False, 'filename': '', 'sha256': '', 'file_count': 0, 'bytes': 0}
    resolved_root = root.resolve()
    resolved_media = media.resolve()
    if resolved_media == resolved_root or resolved_media in resolved_root.parents:
        raise BackupError(t('db_backup_media_unsafe'))
    if snapshot.resolve().is_relative_to(resolved_media):
        raise BackupError(t('db_backup_media_unsafe'))
    return copy_media_tree(root, snapshot, resolved_media, reserve_gib)


def check_media(snapshot: Path, media_info: dict[str, Any] | None) -> None:
    if not media_info or not media_info.get('present'):
        return
    filename = str(media_info.get('filename') or '')
    if filename == INDEX:
        check_media_tree(snapshot, media_info)
        return
    if filename != MEDIA_ARCHIVE:
        raise BackupError(t('db_backup_media_invalid'))
    archive_path = snapshot / filename
    if not archive_path.is_file():
        raise BackupError(t('db_backup_media_missing'))
    digest = sha256_file(archive_path)
    if digest != str(media_info.get('sha256') or ''):
        raise BackupError(t('db_backup_media_checksum'))


def restore_media(
    root: Path, snapshot: Path, media_info: dict[str, Any] | None, *, verified: bool = False,
) -> None:
    if not media_info or not media_info.get('present'):
        return
    if not verified:
        check_media(snapshot, media_info)
    media = resolve_media_dir(root)
    if media_info['filename'] == INDEX:
        restore_media_tree(snapshot, media)
        return
    archive_path = snapshot / MEDIA_ARCHIVE
    media.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, 'r:gz') as archive:
        for member in archive.getmembers():
            name = member.name.replace('\\', '/')
            if member.issym() or member.islnk() or name.startswith('/') or '..' in name.split('/'):
                raise BackupError(t('db_backup_media_unsafe_path'))
        archive.extractall(media, filter='data')
