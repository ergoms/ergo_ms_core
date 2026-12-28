"""Serialize installation of one model across processes without extra dependencies."""

from contextlib import contextmanager
import hashlib
from pathlib import Path

from file_locks import exclusive_file_lock
from project_layout import cache_dir


@contextmanager
def model_lock(root: Path, provider: str, name: str, *, timeout=7200):
    directory = cache_dir(root) / 'model_locks'
    if not directory.resolve().is_relative_to(root.resolve() / 'virtual_env'):
        raise ValueError('Блокировка модели находится вне virtual_env')
    directory.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256((provider + '\0' + name).encode()).hexdigest()
    with exclusive_file_lock(directory / (key + '.lock'), timeout=timeout):
        yield
