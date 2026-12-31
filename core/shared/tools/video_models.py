"""Проверки речевых моделей и чтение доверенного пакета голоса без torch.hub."""

import hashlib
from pathlib import Path
import zipfile

from core.deployment.project_layout import package_dir, virtual_env_dir
from ._local import ToolError, operation
from .events import record

ROOT = Path(__file__).resolve().parents[3]
VOSK_MODEL = 'vosk-model-ru-0.42'
VOSK_FILES = (
    'am/final.mdl', 'conf/mfcc.conf', 'conf/model.conf', 'graph/HCLG.fst',
    'graph/words.txt', 'graph/phones/word_boundary.int', 'ivector/final.ie',
    'ivector/final.mat', 'ivector/final.dubm', 'ivector/global_cmvn.stats',
)
VOICES = {'fr': 'v3_fr', 'ru': 'v3_1_ru', 'en': 'v3_en', 'es': 'v3_es', 'de': 'v3_de'}
VOICE_HASHES = {'fr_v3_fr': '02ed062cfff1c7097324929ca05c455a25d4f610fd14d51b89483126e50f15cb'}


def voice_name(language):
    if language not in VOICES:
        raise ValueError('Неизвестный язык синтеза')
    return f'{language}_{VOICES[language]}'


def model_path(root, name):
    storage = virtual_env_dir(root) / 'trained_models'
    if name == VOSK_MODEL:
        path = storage / name
    elif name in {voice_name(key) for key in VOICES}:
        path = storage / 'silero-tts' / name / 'model.pt'
    else:
        raise ValueError('Неизвестная модель речи')
    if path.resolve() != path.absolute():
        raise ValueError('Ссылка за пределы хранилища моделей')
    return path


def vosk_ready(path):
    try:
        return all(
            (path / rel).resolve() == path / rel and (path / rel).is_file()
            and (path / rel).stat().st_size > 0 for rel in VOSK_FILES
        )
    except OSError:
        return False


def legacy_voice(root, name):
    model_path(root, name)
    speaker = name.split('_', 1)[1]
    return package_dir(root, 'silero-models') / 'src' / 'silero' / 'model' / f'{speaker}.pt'


def voice_ready(path, name):
    try:
        if path.resolve() != path.absolute() or not path.is_file():
            return False
        if digest := VOICE_HASHES.get(name):
            with path.open('rb') as stream:
                return hashlib.file_digest(stream, 'sha256').hexdigest() == digest
        with zipfile.ZipFile(path) as archive:
            return any(member.endswith('/tts_models/model') for member in archive.namelist())
    except (OSError, zipfile.BadZipFile):
        return False


def _read_voice(path):
    # Загрузка через hubconf даже с source=local может обратиться за весами в сеть.
    from torch.package import PackageImporter

    model = PackageImporter(str(path)).load_pickle('tts_models', 'model')
    if not callable(getattr(model, 'apply_tts', None)):
        raise ValueError('Пакет Silero не содержит голос')
    return model


def load_voice(language, *, device='cpu', module='', job_id='', root=ROOT):
    name = voice_name(language)
    try:
        path = model_path(root, name)
        if not path.exists():
            path = legacy_voice(root, name)
        if not voice_ready(path, name):
            raise FileNotFoundError('Голос Silero недоступен. Требуется обновление системы.')
        model = _read_voice(path)
        model.to(device)
    except Exception:
        record('speech.synthesize', 'error', module=module, job_id=job_id, version=name, reason='model_unavailable')
        raise
    return model


def synthesize(model, text, *, language, speaker, module='', job_id=''):
    with operation('speech.synthesize', 'silero-models', module, job_id) as fields:
        fields['version'] = voice_name(language)
        if not isinstance(text, str) or not text.strip():
            raise ToolError('invalid_input', 'Пустая реплика для синтеза')
        try:
            import torch

            with torch.no_grad():
                samples = torch.as_tensor(model.apply_tts(text=text, speaker=speaker, sample_rate=48000))
        except Exception:
            raise ToolError('execution_failed', 'Ошибка синтеза речи') from None
        if samples.ndim != 1 or not samples.numel():
            raise ToolError('invalid_output', 'Голос не вернул звуковые отсчёты')
        return samples
