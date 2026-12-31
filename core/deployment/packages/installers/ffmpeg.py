"""Проверка и обновление пары FFmpeg/FFprobe без замены общего каталога."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / 'core/deployment')]

from console_tags import format_console
from packages.archive import ArchiveInstallError, download_verified, extract_archive
from packages.installer import resolve_platform_archive
from packages.registry import get_package
from project_layout import cache_downloads_dir, cache_tmp_dir, ensure_dir, package_dir
from runtime_requirements.phase import require_installation
from core.shared.tools.video import VideoToolError, _check_files, binary_paths, check_ffmpeg


def _publish(root: Path, payload: Path):
    # В прежних установках рядом с bin лежат данные других потребителей.
    dest = package_dir(root, 'ffmpeg')
    if dest.resolve() != dest or (dest / 'bin').resolve() != dest / 'bin':
        raise ArchiveInstallError('Каталог FFmpeg содержит недопустимую ссылку')
    ensure_dir(dest / 'bin')
    files = [path.relative_to(dest) for path in binary_paths(root)]
    if (payload / 'LICENSE.txt').is_file():
        files.append(Path('LICENSE.txt'))
    for filename in files:
        if ((dest / filename).is_symlink() or (payload / filename).is_symlink()
                or (payload / filename).resolve() != payload / filename):
            raise ArchiveInstallError('Недопустимая ссылка в поставке FFmpeg')
    _check_files(*(payload / path for path in files[:2]))
    # Подготовка на том же диске работает и при отдельном томе кэша в Docker.
    with tempfile.TemporaryDirectory(prefix='.ffmpeg-', dir=dest) as work:
        changed = []
        try:
            for name in files:
                target = dest / name
                new = Path(work) / name.name
                old = new.with_suffix('.backup')
                shutil.copy2(payload / name, new)
                if target.exists():
                    if not target.is_file():
                        raise ArchiveInstallError('Путь программы FFmpeg занят каталогом')
                    os.replace(target, old)
                changed.append((target, old))
                os.replace(new, target)
            check_ffmpeg(root)
        except BaseException:
            for target, old in reversed(changed):
                if old.exists():
                    os.replace(old, target)
                else:
                    target.unlink(missing_ok=True)
            raise


def install(root: Path, *, force=False, refresh=False):
    require_installation()
    root = root.resolve()
    if not (force or refresh):
        try:
            check_ffmpeg(root)
            return
        except VideoToolError:
            pass
    platform = resolve_platform_archive(get_package(root, 'ffmpeg'))
    if platform is None:
        raise ArchiveInstallError('Нет поставки FFmpeg для этой платформы')
    filename = 'ffmpeg-' + platform.url.rsplit('/', 1)[-1]
    archive = download_verified(
        platform.url, cache_downloads_dir(root) / filename, refresh=refresh,
        sha256=platform.sha256, mirrors=platform.mirrors, archive_type=platform.archive,
    )
    with tempfile.TemporaryDirectory(prefix='ffmpeg_', dir=ensure_dir(cache_tmp_dir(root))) as work:
        extract_archive(archive, Path(work), platform.archive)
        entries = list(Path(work).iterdir())
        if len(entries) != 1 or not entries[0].is_dir() or entries[0].is_symlink():
            raise ArchiveInstallError('В архиве FFmpeg требуется один каталог')
        _publish(root, entries[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    try:
        install(args.root, force=args.force, refresh=args.refresh)
    except (OSError, VideoToolError, ArchiveInstallError) as exc:
        print(format_console('error', str(exc)), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
