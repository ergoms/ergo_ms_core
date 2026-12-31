from __future__ import annotations

from contextlib import contextmanager, suppress
import os
from pathlib import Path
import re
import signal
import subprocess
from tempfile import TemporaryDirectory

from core.deployment.project_layout import cache_tmp_dir, ensure_dir, package_dir
from . import events

ROOT = Path(__file__).resolve().parents[3]


class ToolError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def executable(package: Path, candidates: tuple[str, ...], *, minimum=1, system_link=False) -> Path:
    for candidate in candidates:
        path = package / candidate
        try:
            managed = path.resolve().is_relative_to(package.resolve())
            if system_link and path.is_symlink() and path.resolve().name.lower() == path.name.lower():
                managed = True
            if managed and path.is_file() and path.stat().st_size >= minimum and os.access(path, os.X_OK):
                return path
        except OSError:
            continue
    raise ToolError('tool_missing', f'На этом узле недоступен пакет {package.name}.')


def package_version(name: str) -> str:
    try:
        value = (package_dir(ROOT, name) / 'VERSION').read_text(encoding='utf-8').strip()
    except (OSError, UnicodeError):
        return ''
    return value if re.fullmatch(r'\d+(?:\.\d+){1,4}', value) else ''


@contextmanager
def operation(name: str, package: str, module: str, job_id: str):
    fields = dict(module=module, job_id=job_id, version=package_version(package))
    try:
        yield fields
    except ToolError as exc:
        events.record(name, 'error', reason=exc.code, **fields)
        raise
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        code = 'timeout' if isinstance(exc, TimeoutError) else 'execution_failed'
        events.record(name, 'error', reason=code, **fields)
        raise ToolError(code, f'Не удалось выполнить операцию {name}.') from exc
    else:
        events.record(name, 'success', **fields)


@contextmanager
def workspace(prefix: str, root: Path | None = None):
    parent = ensure_dir(cache_tmp_dir(root or ROOT))
    with TemporaryDirectory(prefix=prefix, dir=parent) as tmp:
        yield Path(tmp)


def child_env(work: Path, libraries=()) -> dict[str, str]:
    env = os.environ.copy()
    env.pop('ERGO_TOOLS_PHASE', None)
    for key in ('TMPDIR', 'TMP', 'TEMP', 'HOME', 'XDG_CACHE_HOME', 'XDG_CONFIG_HOME'):
        env[key] = str(work)
    if os.name == 'posix':
        dirs = [str(path) for path in libraries if path.is_dir()]
        if dirs:
            env['LD_LIBRARY_PATH'] = os.pathsep.join(filter(None, (*dirs, env.get('LD_LIBRARY_PATH'))))
    return env


def _stop(process: subprocess.Popen) -> None:
    if os.name == 'posix':
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
    else:
        import psutil

        with suppress(psutil.NoSuchProcess):
            children = psutil.Process(process.pid).children(recursive=True)
            for child in reversed(children):
                with suppress(psutil.NoSuchProcess):
                    child.kill()
            psutil.wait_procs(children, timeout=5)
    process.kill()
    process.wait()


def _run(args: list[str], work: Path, env: dict[str, str], *, timeout=15, data=None) -> bytes:
    try:
        with subprocess.Popen(
            args, cwd=work, env=env, stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=os.name == 'posix',
        ) as process:
            try:
                output, error = process.communicate(data, timeout=timeout)
            except BaseException:
                _stop(process)
                raise
    except subprocess.TimeoutExpired as exc:
        raise ToolError('timeout', 'Истекло время выполнения операции.') from exc
    except OSError as exc:
        raise ToolError('tool_missing', 'Не удалось запустить программу на этом узле.') from exc
    if process.returncode:
        if b'error while loading shared libraries' in error:
            raise ToolError('resource_missing', 'Для запуска программы не хватает системных библиотек.')
        raise ToolError('execution_failed', 'Программа завершилась с ошибкой.')
    return output


def version(output: bytes, product: str) -> str:
    match = re.search(rb'\b(\d+(?:\.\d+){1,4})\b', output)
    if not match or product.lower().encode() not in output.lower():
        raise ToolError('tool_incompatible', f'Не удалось проверить версию {product}.')
    return match[1].decode()
