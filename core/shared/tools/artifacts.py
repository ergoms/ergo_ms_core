"""GGUF versions owned by training runs. Registration is a separate release step."""

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from core.deployment.file_locks import exclusive_file_lock
from core.deployment.project_layout import virtual_env_dir


def directory(root, module, name):
    if not all(re.fullmatch(r'[a-z0-9][a-z0-9_-]*', value) for value in (module, name)):
        raise ValueError('Недопустимый идентификатор результата обучения')
    folder = virtual_env_dir(root.resolve()) / 'trained_models' / 'artifacts' / module / name
    if folder.resolve() != folder:
        raise ValueError('Ссылка за пределы хранилища результатов')
    return folder


def _write(path, data):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, encoding='utf8', delete=False) as handle:
        temp = Path(handle.name)
        json.dump(data, handle, ensure_ascii=False, allow_nan=False)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def digest(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size < 24:
        raise ValueError('Результат обучения не найден или повреждён')
    with path.open('rb') as stream:
        if stream.read(4) != b'GGUF' or int.from_bytes(stream.read(4), 'little') not in (2, 3):
            raise ValueError('Неподдерживаемый GGUF')
        stream.seek(0)
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stage(root, module, name, base, gguf, metrics):
    """Move the generated file on the same filesystem, with no second multi-GB copy."""
    folder = directory(root, module, name)
    folder.mkdir(parents=True, exist_ok=True)
    if not gguf.resolve().is_relative_to(virtual_env_dir(root.resolve())):
        raise ValueError('Результат обучения вне окружения проекта')
    with exclusive_file_lock(folder / 'publication.lock', timeout=60):
        checksum = digest(gguf)
        path = folder / (checksum + '.gguf')
        if not path.exists():
            os.replace(gguf, path)
        elif digest(path) != checksum:
            raise ValueError('Неверная контрольная сумма сохранённого файла')
        record = dict(module=module, name=name, base=base, sha256=checksum, metrics=metrics)
        _write(folder / (checksum + '.json'), record)
        _write(folder / 'pending.json', record)
        return path


def published(root, module, name):
    path = directory(root, module, name) / 'published.json'
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding='utf8'))
    checksum = data['sha256']
    if not re.fullmatch('[a-f0-9]{64}', checksum):
        raise ValueError('Недопустимая версия модели')
    return f'{name}:{checksum[:16]}'


def publish(root, module, name, base, register):
    if os.environ.get('ERGO_TOOLS_PHASE') != 'update':
        raise ValueError('Публикация модели разрешена только при обновлении системы')
    folder = directory(root, module, name)
    pending = folder / 'pending.json'
    if not pending.is_file():
        return None
    with exclusive_file_lock(folder / 'publication.lock', timeout=60):
        if not pending.is_file():
            return None
        record = json.loads(pending.read_text(encoding='utf8'))
        checksum = record['sha256']
        if (not re.fullmatch('[a-f0-9]{64}', checksum) or record['module'] != module
                or record['name'] != name or record['base'] != base):
            raise ValueError('Несовместимая версия результата обучения')
        path = folder / (checksum + '.gguf')
        if digest(path) != checksum:
            raise ValueError('Контрольная сумма GGUF не совпадает с результатом обучения')
        tag = f'{name}:{checksum[:16]}'
        if published(root, module, name) != tag:
            register(tag, path)
            _write(folder / 'published.json', record)
        pending.unlink()
        return tag
