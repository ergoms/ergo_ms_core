"""Локальные преобразования LibreOffice с общей блокировкой между воркерами."""

from __future__ import annotations

from collections.abc import Iterable
from contextlib import contextmanager
import errno
import os
from pathlib import Path
import shutil
import threading
from time import monotonic
from zipfile import ZipFile

from core.deployment.file_locks import exclusive_file_lock
from core.deployment.project_layout import cache_tmp_dir, ensure_dir, package_dir, packages_dir
from ._local import ROOT, ToolError, _run, child_env, executable, operation, version, workspace

_OFFICE_LOCK = threading.Lock()
_PDF = 'pdf:writer_pdf_Export'
_BOOKMARKS = ':{"ExportBookmarks":{"type":"boolean","value":"true"}}'
_FORMATS = {'pdf': '.docx', 'docx': '.doc', 'png': '.svg'}


def soffice_path(root: Path | None = None) -> Path:
    # В Windows консольный запускатель .com возвращает код и вывод дочернего процесса.
    names = ('program/soffice.com', 'program/soffice.exe') if os.name == 'nt' else ('program/soffice', 'soffice')
    return executable(package_dir(root or ROOT, 'libreoffice'), names)


def font_directory(root: Path | None = None) -> Path:
    base = package_dir(root or ROOT, 'libreoffice')
    for folder in (base / 'share/fonts/truetype', base / 'fonts/truetype'):
        if all((folder / f'Liberation{name}-Regular.ttf').is_file()
               and (folder / f'Liberation{name}-Regular.ttf').stat().st_size > 1024
               for name in ('Sans', 'Serif')):
            return folder
    raise ToolError('resource_missing', 'В поставке LibreOffice отсутствуют шрифты Liberation Sans или Serif.')


def _environment(work: Path, root: Path | None = None):
    base = package_dir(root or ROOT, 'libreoffice')
    env = child_env(work, [
        base / 'sysroot/usr/lib/x86_64-linux-gnu', base / 'sysroot/lib/x86_64-linux-gnu', base / 'program',
    ])
    env['SAL_USE_VCLPLUGIN'] = 'svp'
    return env


def _command(work: Path, root: Path | None = None):
    profile = (work / 'profile').as_uri()
    return [str(soffice_path(root)), f'-env:UserInstallation={profile}', '--headless', '--norestore']


def probe(root: Path | None = None) -> str:
    with workspace('office-check-', root) as work:
        output = _run([*_command(work, root), '--version'], work, _environment(work, root))
        font_directory(root)
        return version(output, 'LibreOffice')


@contextmanager
def _conversion_lock(timeout: int):
    deadline = monotonic() + timeout
    path = ensure_dir(cache_tmp_dir(ROOT)) / 'libreoffice.lock'
    if not _OFFICE_LOCK.acquire(timeout=timeout):
        raise ToolError('timeout', 'LibreOffice занят другим заданием.')
    try:
        with exclusive_file_lock(path, timeout=max(0, deadline - monotonic())):
            yield
    finally:
        _OFFICE_LOCK.release()


def _validate(path: Path, target: str) -> None:
    try:
        if not path.is_file() or path.is_symlink() or not path.stat().st_size:
            raise ValueError
        if target == 'pdf':
            import pymupdf

            with pymupdf.open(path) as document:
                if not document.is_pdf or document.is_repaired or document.needs_pass or not len(document):
                    raise ValueError
                for page in document:
                    if page.rect.is_empty:
                        raise ValueError
        elif target == 'png':
            from PIL import Image

            with Image.open(path, formats=['PNG']) as image:
                image.verify()
        else:
            with ZipFile(path) as docx:
                if 'word/document.xml' not in docx.namelist() or docx.testzip():
                    raise ValueError
    except ImportError as exc:
        raise ToolError('resource_missing', 'Недоступна библиотека проверки документа.') from exc
    except Exception as exc:
        raise ToolError('invalid_output', 'LibreOffice не создал читаемый документ.') from exc


def _publish(generated: list[Path], destinations: list[Path], staging: Path) -> None:
    replaced = []
    try:
        for index, (source, dest) in enumerate(zip(generated, destinations, strict=True)):
            previous = None
            if dest.exists():
                previous = staging / f'{index}.previous'
                shutil.copy2(dest, previous)
            try:
                source.replace(dest)
            except OSError as exc:
                if exc.errno != errno.EXDEV:
                    raise
                # У кэша и каталога готовых отчётов могут быть разные тома.
                # Запоминаем замену до начала записи, чтобы откатить и неполную копию.
                replaced.append((dest, previous, True))
                shutil.copy2(source, dest)
            else:
                replaced.append((dest, previous, False))
    except BaseException:
        for dest, previous, copied in reversed(replaced):
            if previous is None:
                dest.unlink(missing_ok=True)
            elif copied:
                shutil.copy2(previous, dest)
            else:
                previous.replace(dest)
        raise


def _convert(files, output_dir, target, export_filter, timeout, module, job_id):
    with operation(f'document.to_{target}', 'libreoffice', module, job_id):
        sources = [Path(path).absolute() for path in files]
        output = Path(output_dir).resolve()
        if (type(timeout) is not int or not 1 <= timeout <= 600 or not sources
                or not output.is_relative_to(ROOT) or output.is_relative_to(packages_dir(ROOT))
                or any(not path.is_relative_to(ROOT) or path.resolve() != path or path.is_relative_to(packages_dir(ROOT))
                       or path.suffix.lower() != _FORMATS[target] or not path.is_file() for path in sources)):
            raise ToolError('invalid_input', 'Проверьте исходные файлы и рабочий каталог задания.')
        destinations = [output / f'{path.stem}.{target}' for path in sources]
        if (len({path.name.casefold() for path in destinations}) != len(sources)
                or any(path.is_symlink() or (path.exists() and not path.is_file()) for path in destinations)):
            raise ToolError('invalid_input', 'Проверьте имена выходных документов.')
        with _conversion_lock(timeout), workspace('office-') as work:
            command = _command(work)
            font_directory()
            # Копии защищают исходники от файлов блокировки Writer и ограничивают длину команды.
            inputs = []
            for index, path in enumerate(sources):
                name = f'{index}{_FORMATS[target]}'
                shutil.copyfile(path, work / name)
                inputs.append(name)
            staging = ensure_dir(work / 'output')
            args = [*command, '--convert-to', export_filter, '--outdir', str(staging), *inputs]
            _run(args, work, _environment(work), timeout=timeout)
            generated = [staging / f'{index}.{target}' for index in range(len(inputs))]
            if set(staging.iterdir()) != set(generated):
                raise ToolError('invalid_output', 'LibreOffice вернул неполный комплект документов.')
            for path in generated:
                _validate(path, target)
            output.mkdir(parents=True, exist_ok=True)
            _publish(generated, destinations, staging)
        return destinations


def to_pdf(
    files: Iterable[Path], *, output_dir: Path, bookmarks: bool = False, timeout: int = 120,
    module: str = '', job_id: str = '',
) -> list[Path]:
    export_filter = _PDF + (_BOOKMARKS if bookmarks else '')
    return _convert(files, output_dir, 'pdf', export_filter, timeout, module, job_id)


def to_docx(source: Path, *, output_dir: Path, timeout=180, module='', job_id='') -> Path:
    return _convert([source], output_dir, 'docx', 'docx', timeout, module, job_id)[0]


def to_png(
    source: Path, *, output_dir: Path, width: int, height: int, timeout=180, module='', job_id='',
) -> Path:
    if any(type(size) is not int or not 1 <= size <= 16384 for size in (width, height)) or width * height > 64_000_000:
        raise ToolError('invalid_input', 'Проверьте размер рисунка.')
    export_filter = ('png:draw_png_Export:{"PixelWidth":{"type":"long","value":"%d"},'
                     '"PixelHeight":{"type":"long","value":"%d"}}' % (width, height))
    return _convert([source], output_dir, 'png', export_filter, timeout, module, job_id)[0]
