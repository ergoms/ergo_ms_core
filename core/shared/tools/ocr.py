"""Распознавание одной страницы и доступ к словарям без изменения окружения воркера."""

from __future__ import annotations

from io import BytesIO
import os
from pathlib import Path
import re
import struct

from core.deployment.project_layout import package_dir
from ._local import ROOT, ToolError, _run, child_env, executable, operation, version, workspace

_LANGUAGES = ('rus', 'eng')


def tesseract_path(root: Path | None = None) -> Path:
    directory = package_dir(root or ROOT, 'tesseract')
    names = ('tesseract.exe', 'bin/tesseract.exe', 'tesseract-ocr/tesseract.exe') if os.name == 'nt' else (
        'bin/tesseract', 'tesseract', 'tesseract-ocr/tesseract',
    )
    return executable(directory, names, minimum=1025, system_link=os.name == 'nt')


def _dictionary_ready(path: Path) -> bool:
    # В заголовке traineddata записаны смещения всех компонентов. Список языков
    # Tesseract строит по именам файлов и показывает даже оборванную загрузку.
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size < 1024:
            return False
        with path.open('rb') as stream:
            count = int.from_bytes(stream.read(4), 'little')
            if not 1 <= count <= 128:
                return False
            offsets = struct.unpack(f'<{count}q', stream.read(count * 8))
            populated = [offset for offset in offsets if offset != -1]
            return bool(populated and populated[0] == 4 + count * 8
                        and populated == sorted(populated) and populated[-1] < path.stat().st_size)
    except (OSError, struct.error):
        return False


def _tessdata(languages, root):
    directory = package_dir(root or ROOT, 'tesseract') / 'tessdata'
    if not 1 <= len(languages) <= len(_LANGUAGES) or any(lang not in _LANGUAGES for lang in languages):
        raise ToolError('invalid_input', 'Неизвестный язык распознавания.')
    for language in languages:
        if not _dictionary_ready(directory / f'{language}.traineddata'):
            raise ToolError('resource_missing', f'Недоступны языковые данные Tesseract ({language}).')
    return directory


def tessdata(languages=_LANGUAGES, *, root: Path | None = None, module='', job_id='') -> Path:
    if not module and not job_id:
        return _tessdata(tuple(languages), root)
    with operation('ocr.tessdata', 'tesseract', module, job_id):
        return _tessdata(tuple(languages), root)


def _command(binary, directory, languages):
    return [str(binary), 'stdin', 'stdout', '--tessdata-dir', str(directory), '-l', '+'.join(languages)]


def probe(root: Path | None = None, *, languages=_LANGUAGES) -> str:
    binary = tesseract_path(root)
    languages = tuple(languages)
    directory = _tessdata(languages, root)
    with workspace('ocr-check-', root) as work:
        env = child_env(work)
        env['TESSDATA_PREFIX'] = str(directory)
        result = version(_run([str(binary), '--version'], work, env), 'tesseract')
        # При совместной загрузке движок может пропустить повреждённый язык.
        blank = b'P5\n64 32\n255\n' + b'\xff' * 2048
        for language in languages:
            try:
                _run(_command(binary, directory, [language]), work, env, data=blank)
            except ToolError as exc:
                if exc.code != 'execution_failed':
                    raise
                raise ToolError('resource_missing', f'Не удалось загрузить язык Tesseract ({language}).') from exc
        return result


def page(image, *, languages=_LANGUAGES, single_character=False, characters='', timeout=60, module='', job_id='') -> str:
    with operation('ocr.page', 'tesseract', module, job_id):
        languages = tuple(languages)
        binary = tesseract_path()
        directory = _tessdata(languages, None)
        if (type(timeout) is not int or not 1 <= timeout <= 180 or image.width * image.height > 64_000_000
                or not re.fullmatch(r'[\w*]{0,256}', characters)):
            raise ToolError('invalid_input', 'Проверьте размер изображения и параметры распознавания.')
        args = _command(binary, directory, languages)
        if single_character:
            args.extend(['--psm', '10'])
        if characters:
            args.extend(['-c', f'tessedit_char_whitelist={characters}'])
        with workspace('ocr-') as work, BytesIO() as data:
            env = child_env(work)
            env['TESSDATA_PREFIX'] = str(directory)
            image.save(data, format='PNG')
            result = _run(args, work, env, timeout=timeout, data=data.getvalue())
            return result.decode('utf-8')
