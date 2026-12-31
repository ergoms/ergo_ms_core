"""Установка кода Silero из фиксированной ревизии без получения голосов."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / 'core/deployment')]

from console_tags import format_console
from packages.registry import get_package
from project_layout import ensure_dir, package_dir
from runtime_requirements.phase import require_installation

NAME = 'silero-models'
REPO = 'https://github.com/snakers4/silero-models.git'


def _git(repo, *args):
    return subprocess.run(['git', *args], cwd=repo, check=True, stdout=subprocess.PIPE,
                          text=True, timeout=300).stdout.strip()


def _ready(directory, revision):
    if not (directory / '.git').is_dir():
        return False
    if not all((directory / path).is_file() and (directory / path).stat().st_size
               for path in ('hubconf.py', 'src/silero/silero.py', 'models.yml')):
        return False
    return _git(directory, 'rev-parse', 'HEAD') == revision


def install(root, *, force=False):
    require_installation()
    root = root.resolve()
    dest = package_dir(root, NAME)
    revision = get_package(root, NAME).version
    if not re.fullmatch('[a-f0-9]{40}', revision) or dest.resolve() != dest:
        raise ValueError('Проверьте ревизию и каталог silero-models')
    if _ready(dest, revision) and not force:
        return
    # В прежних клонах могут оставаться голоса. Сохраняем такой клон целиком.
    with tempfile.TemporaryDirectory(prefix='.silero-', dir=ensure_dir(dest.parent)) as work:
        stage = Path(work) / 'repo'
        stage.mkdir()
        _git(stage, 'init', '--quiet')
        _git(stage, 'remote', 'add', 'origin', REPO)
        _git(stage, 'fetch', '--depth=1', 'origin', revision)
        _git(stage, 'checkout', '--detach', '--quiet', revision)
        if not _ready(stage, revision):
            raise ValueError('Неполная поставка silero-models')
        backup = dest.with_name(NAME + '.backup-' + Path(work).name)
        if dest.exists():
            os.replace(dest, backup)
        try:
            os.replace(stage, dest)
        except OSError:
            if backup.exists():
                os.replace(backup, dest)
            raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    try:
        install(args.root, force=args.force)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(format_console('error', str(exc)), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
