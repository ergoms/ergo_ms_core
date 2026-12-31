"""Локальные операции с медиафайлами. Входы локализует доверенный клиент media_api."""

from contextlib import contextmanager
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave

from core.deployment.project_layout import cache_dir, cache_tmp_dir, package_dir
from core.shared.media_zones import load_media_zones
from ._local import ToolError as VideoToolError, child_env, operation

ROOT = Path(__file__).resolve().parents[3]
_FORMATS = 'mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,asf,flv,mpeg,mpegts,ogg,wav'
_STYLE = {
    'FontSize', 'PrimaryColour', 'BackColour', 'BorderStyle', 'Outline',
    'OutlineColour', 'Shadow', 'Alignment', 'MarginV', 'MarginL', 'MarginR',
}


def binary_paths(root: Path = ROOT) -> tuple[Path, Path]:
    directory = package_dir(root, 'ffmpeg') / 'bin'
    suffix = '.exe' if sys.platform == 'win32' else ''
    return directory / ('ffmpeg' + suffix), directory / ('ffprobe' + suffix)


def _run(argv, *, timeout=15, cwd=None):
    try:
        return subprocess.run(
            [str(part) for part in argv], check=True, capture_output=True,
            stdin=subprocess.DEVNULL, timeout=timeout, cwd=cwd,
            env=child_env(cwd) if cwd else None,
        ).stdout
    except subprocess.TimeoutExpired:
        raise VideoToolError('timeout', 'Превышено время обработки медиафайла') from None
    except subprocess.CalledProcessError:
        raise VideoToolError('execution_failed', 'Ошибка обработки медиафайла') from None
    except OSError:
        raise VideoToolError('launch_failed', 'Не удалось запустить FFmpeg или FFprobe') from None


@lru_cache(maxsize=8)
def _check_pair(encoder, probe, fingerprints):
    versions = []
    for path, name in ((encoder, 'ffmpeg'), (probe, 'ffprobe')):
        output = _run([path, '-version']).decode(errors='replace')
        match = re.match(rf'{name} version (n?8\.1(?:[.\-][\w.-]+)?)\s', output)
        if not match:
            raise VideoToolError('version_mismatch', 'Требуется поставка FFmpeg 8.1')
        versions.append(match[1])
    if versions[0] != versions[1]:
        raise VideoToolError('version_mismatch', 'Версии FFmpeg и FFprobe различаются')
    for flag, required in (
        ('-encoders', {'libx264', 'aac', 'pcm_s16le'}),
        ('-filters', {'subtitles', 'amix', 'volume'}),
    ):
        output = _run([encoder, '-hide_banner', flag]).decode(errors='replace')
        available = {parts[1] for line in output.splitlines() if len(parts := line.split()) > 1}
        if not required <= available:
            raise VideoToolError('resource_missing', 'Отсутствуют кодеки или фильтры FFmpeg')
    return versions[0]


def _check_files(encoder: Path, probe: Path) -> str:
    fingerprints = []
    for path in (encoder, probe):
        if not path.is_file() or path.is_symlink():
            raise VideoToolError('not_installed', 'На узле обработки нужны FFmpeg и FFprobe')
        if not os.access(path, os.X_OK):
            raise VideoToolError('launch_failed', 'Нет права на запуск FFmpeg или FFprobe')
        stat = path.stat()
        fingerprints.append((stat.st_ino, stat.st_size, stat.st_mtime_ns))
    return _check_pair(encoder, probe, tuple(fingerprints))


def check_ffmpeg(root: Path = ROOT) -> str:
    encoder, probe = binary_paths(root.resolve())
    if encoder.parent.resolve() != encoder.parent:
        raise VideoToolError('not_installed', 'Недопустимый каталог FFmpeg')
    return _check_files(encoder, probe)


@contextmanager
def _operation(name, module, job_id):
    with operation(name, 'ffmpeg', module, job_id) as fields:
        fields['version'] = check_ffmpeg()
        try:
            yield
        except (OSError, ValueError, TypeError, wave.Error, EOFError):
            raise VideoToolError('invalid_output', 'Не удалось обработать медиафайл') from None


def _work_roots():
    return (Path(os.environ.get('MEDIA_SCRATCH_ROOT') or cache_dir(ROOT) / 'scratch'), cache_tmp_dir(ROOT))


def _source(path):
    source = Path(path)
    if not source.is_absolute() or source.is_symlink() or not source.is_file():
        raise VideoToolError('invalid_input', 'Нужен локальный медиафайл')
    source = source.resolve()
    roots = (*_work_roots(), ROOT / 'media', Path(os.environ.get('MEDIA_CACHE_ROOT') or cache_dir(ROOT) / 'media'))
    if not any(source.is_relative_to(base.resolve()) for base in roots):
        zones = load_media_zones()
        if not any(z.mode == 'local' and source.is_relative_to(Path(z.root).resolve()) for z in zones):
            raise VideoToolError('invalid_input', 'Файл находится вне хранилища медиа')
    return source


def _input(path):
    return ['-protocol_whitelist', 'file', '-format_whitelist', _FORMATS, '-i', _source(path)]


def _metadata(path):
    data = json.loads(_run([
        binary_paths()[1], '-v', 'error', '-show_entries',
        'stream=codec_type,codec_name,width,height,duration:stream_side_data=rotation:format=duration',
        '-of', 'json', *_input(path),
    ], timeout=60))
    if not isinstance(data, dict) or not data.get('streams'):
        raise VideoToolError('invalid_output', 'FFprobe не обнаружил потоков')
    return data


def probe(path, *, module='', job_id=''):
    with _operation('media.probe', module, job_id):
        return _metadata(path)


@contextmanager
def _output(path, suffix):
    target = Path(path)
    directory = target.parent.resolve()
    if (not target.is_absolute() or target.suffix.lower() != suffix or target.is_symlink()
            or not any(directory.is_relative_to(Path(base).resolve()) for base in _work_roots())):
        raise VideoToolError('invalid_input', 'Результат должен находиться в рабочем каталоге задания')
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='media_', dir=directory) as work:
        result = Path(work) / ('output' + suffix)
        yield result
        if suffix == '.wav':
            with wave.open(str(result), 'rb') as audio:
                if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, 44100) or not audio.readframes(1):
                    raise VideoToolError('invalid_output', 'Нет звуковой дорожки PCM')
        else:
            streams = _metadata(result)['streams']
            if not any(item.get('codec_type') == 'video' for item in streams):
                raise VideoToolError('invalid_output', 'В результате отсутствует видеопоток')
        os.replace(result, directory / target.name)


def _transcode(output, args):
    _run([binary_paths()[0], '-nostdin', '-loglevel', 'error', '-n', *args, output],
         timeout=7200, cwd=output.parent)


def extract_audio(video, output, *, module='', job_id=''):
    with _operation('media.transcode', module, job_id), _output(output, '.wav') as result:
        _transcode(result, [*_input(video), '-map', '0:a:0', '-vn', '-ac', '1',
                            '-ar', '44100', '-c:a', 'pcm_s16le', '-f', 'wav'])


def _volume(value):
    try:
        value = float(value)
    except (ValueError, TypeError):
        raise VideoToolError('invalid_input', 'Некорректная громкость') from None
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise VideoToolError('invalid_input', 'Громкость должна быть от 0 до 1')
    return value


def mix_audio(video, output, *, original_volume, overlay=None, overlay_volume=1.0, module='', job_id=''):
    with _operation('media.transcode', module, job_id), _output(output, '.mp4') as result:
        args = _input(video)
        graph = f'[0:a:0]volume={_volume(original_volume)}'
        if overlay is not None:
            args += _input(overlay)
            graph += (f'[a0];[1:a:0]volume={_volume(overlay_volume)}[a1];'
                      '[a0][a1]amix=inputs=2:duration=first:dropout_transition=2')
        _transcode(result, [*args, '-filter_complex', graph + '[aout]', '-map', '0:v:0',
                            '-map', '[aout]', '-c:v', 'copy', '-c:a', 'aac'])


def burn_subtitles(video, subtitles, output, *, style, module='', job_id=''):
    with _operation('media.transcode', module, job_id), _output(output, '.mp4') as result:
        # Фильтр видит только фиксированное имя. Введённый путь может содержать кавычки и запятые.
        source = _source(subtitles)
        with source.open('rb') as stream:
            header = stream.read(256).decode('utf-8-sig', errors='replace')
        if source.suffix.lower() != '.srt' or not re.match(r'\s*\d+\s+\d+:\d+:\d+,\d+\s+-->', header):
            raise VideoToolError('invalid_input', 'Нужен локальный файл SRT')
        shutil.copyfile(source, result.parent / 'text.srt')
        if not isinstance(style, dict):
            raise VideoToolError('invalid_input', 'Некорректный формат стиля субтитров')
        for key, value in style.items():
            value = str(value)
            if key not in _STYLE or not re.fullmatch(r'(?:[0-9]{1,3}|&H[0-9a-fA-F]{6,8}&?)', value):
                raise VideoToolError('invalid_input', 'Недопустимый стиль субтитров')
        options = ','.join(f'{key}={value}' for key, value in style.items())
        _transcode(result, [*_input(video), '-vf', f"subtitles=text.srt:force_style='{options}'",
                            '-c:v', 'libx264', '-c:a', 'copy'])
