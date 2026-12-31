"""Поставка весов Vosk. Предыдущий каталог сохраняется при замене."""

import os
from pathlib import Path
import tempfile
from uuid import uuid4

from core.shared.tools.video_models import VOSK_MODEL, model_path, vosk_ready
from packages.archive import ArchiveInstallError, download_verified, extract_archive
from project_layout import cache_downloads_dir, ensure_dir
from runtime_requirements.phase import require_installation


def install(root: Path, *, force=False):
    require_installation()
    dest = model_path(root, VOSK_MODEL)
    if vosk_ready(dest) and not force:
        return
    filename = f'{VOSK_MODEL}.zip'
    archive = download_verified(
        f'https://alphacephei.com/vosk/models/{filename}',
        cache_downloads_dir(root) / filename, archive_type='zip', refresh=force,
    )
    with tempfile.TemporaryDirectory(prefix='.vosk-', dir=ensure_dir(dest.parent)) as work:
        extract_archive(archive, Path(work), 'zip')
        staged = Path(work) / VOSK_MODEL
        if not vosk_ready(staged):
            raise ArchiveInstallError('Неполный комплект весов Vosk')
        backup = dest.with_name(dest.name + '.backup-' + uuid4().hex)
        if dest.exists():
            os.replace(dest, backup)
        try:
            os.replace(staged, dest)
        except OSError:
            if backup.exists():
                os.replace(backup, dest)
            raise
