"""Провайдер speech для индекса моделей ядра. Только install изменяет хранилище."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / 'core/deployment')]

from core.shared.tools.video_models import (
    VOICE_HASHES, VOSK_MODEL, _read_voice, legacy_voice, model_path, voice_ready, vosk_ready,
)
from lifecycle.modules.catalog import ModuleCatalog
from packages.archive import ArchiveInstallError, download_verified
from packages.installers import vosk
from project_layout import cache_downloads_dir, ensure_dir
from runtime_requirements import model_entries
from runtime_requirements.phase import require_installation


def _declarations(root):
    models = {}
    for module in ModuleCatalog.from_env(root).iter_module_dirs():
        for entry in model_entries(module, 'speech'):
            name = entry.get('name', '')
            model_path(root, name)
            if name not in models or entry['required']:
                models[name] = dict(required=entry['required'], source_module=module.name,
                                    source_file=str(module / 'runtime_requirements.yaml'))
    return models


def _record(root, name, metadata):
    path = model_path(root, name)
    ready = vosk_ready(path) if name == VOSK_MODEL else voice_ready(path, name)
    reason = '' if ready else 'model_incomplete' if path.exists() else 'model_missing'
    if not ready and name != VOSK_MODEL and voice_ready(legacy_voice(root, name), name):
        reason = 'model_migration_required'
    return dict(name=name, ready=ready, local_path=str(path) if ready else None,
                reason=reason, **metadata)


def _install_voice(root, name, *, force=False):
    require_installation()
    dest = model_path(root, name)
    if not force and voice_ready(dest, name):
        return
    language, speaker = name.split('_', 1)
    source = legacy_voice(root, name)
    if force or not voice_ready(source, name):
        source = download_verified(
            f'https://models.silero.ai/models/tts/{language}/{speaker}.pt',
            cache_downloads_dir(root) / f'silero-{speaker}.pt',
            archive_type='zip', sha256=VOICE_HASHES.get(name), refresh=force,
        )
    with tempfile.TemporaryDirectory(prefix='.voice-', dir=ensure_dir(dest.parent)) as work:
        staged = Path(work) / 'model.pt'
        shutil.copyfile(source, staged)
        if not voice_ready(staged, name):
            raise ArchiveInstallError('Неполный пакет голоса Silero')
        _read_voice(staged)
        os.replace(staged, dest)


def run(root, action, name='', *, force=False):
    if action == 'install':
        require_installation()
    models = _declarations(root)
    if action == 'list':
        return {'models': [_record(root, key, meta) for key, meta in sorted(models.items())]}
    if name not in models:
        raise ValueError('Модель речи не объявлена активными модулями')
    if action == 'install':
        if name == VOSK_MODEL:
            vosk.install(root, force=force)
        else:
            _install_voice(root, name, force=force)
    return _record(root, name, models[name])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('list', 'resolve', 'install'))
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--model', default='')
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    try:
        # Протокол провайдера резервирует stdout для одного JSON-ответа.
        with redirect_stdout(sys.stderr):
            result = run(args.root.resolve(), args.action, args.model, force=args.force)
        print(json.dumps(result, ensure_ascii=True))
    except (OSError, RuntimeError, ValueError, ArchiveInstallError) as exc:
        print(f'[ERROR] {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
