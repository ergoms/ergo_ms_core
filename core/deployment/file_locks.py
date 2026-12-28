"""Межпроцессные блокировки, которые ОС снимает при закрытии файла."""

from contextlib import contextmanager
import errno
import os
from pathlib import Path
import time


@contextmanager
def exclusive_file_lock(path: Path, *, timeout: float = 0):
    deadline = time.monotonic() + timeout
    with path.open('a+b') as stream:
        if os.fstat(stream.fileno()).st_size == 0:
            stream.write(b'0')
            stream.flush()
        while True:
            try:
                stream.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise
                if time.monotonic() >= deadline:
                    raise TimeoutError('Файл занят другим процессом') from exc
                time.sleep(0.1)
        yield
