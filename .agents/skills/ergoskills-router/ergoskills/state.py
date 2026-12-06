"""Store the last complete revision of a task in its project workspace."""

import errno
import json
import os
from pathlib import Path, PureWindowsPath
import re
import tempfile
from typing import BinaryIO

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from ._schemas import error_message, load_validator


VALIDATOR = load_validator("task-state.schema.json")


class StateConflict(RuntimeError):
    """The expected revision changed or another writer owns the task lock."""


def _task_path(project_root: Path, task_id: str) -> Path:
    if (
        not isinstance(task_id, str)
        or len(task_id) > 64
        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", task_id)
        or PureWindowsPath(task_id).is_reserved()
    ):
        raise ValueError(f"Invalid task ID: {task_id!r}")
    root = project_root.resolve(strict=True)
    directory = root / ".ergoskills" / "state"
    path = directory / f"{task_id}.json"
    try:
        resolved = path.resolve()
    except RuntimeError as exc:
        raise ValueError("The task state path has a filesystem link loop") from exc
    if resolved != path or path.is_symlink() or directory.is_symlink() or directory.parent.is_symlink():
        raise ValueError("The task state path must be inside the project's state directory")
    return path


def _validate(state: dict) -> None:
    error = next(VALIDATOR.iter_errors(state), None)
    if error is not None:
        raise ValueError(f"Invalid task state: {error_message(error)}")
    if type(state["revision"]) is not int:
        raise ValueError("Invalid task state: revision must be encoded as a JSON integer")


def _read_record(path: Path, task_id: str) -> dict | None:
    try:
        contents = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    state = json.loads(contents)
    _validate(state)
    if state["task_id"] != task_id:
        raise ValueError(f"Task record ID {state['task_id']!r} does not match {task_id!r}")
    return state


def read_task(project_root: Path, task_id: str) -> dict | None:
    """Read the current task revision, or return None for an absent task."""
    return _read_record(_task_path(project_root, task_id), task_id)


def _replace_record(path: Path, state: dict) -> None:
    data = json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent, prefix=f".{path.stem}.",
            suffix=".tmp", delete=False,
        ) as staged:
            temporary = Path(staged.name)
            staged.write(data)
            staged.flush()
            os.fsync(staged.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _acquire_lock(owner: BinaryIO, task_id: str) -> None:
    try:
        if os.name == "nt":
            owner.seek(0)
            msvcrt.locking(owner.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(owner.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno not in {errno.EACCES, errno.EAGAIN}:
            raise
        raise StateConflict(f"Task {task_id!r} is locked") from exc


def write_task(project_root: Path, state: dict, expected_revision: int | None) -> dict:
    """Create or replace a validated task revision under an exclusive lock."""
    if not isinstance(state, dict):
        raise ValueError("Task state must be a JSON object")
    if expected_revision is not None and (type(expected_revision) is not int or expected_revision < 1):
        raise ValueError("Expected revision must be a positive integer or None")
    task_id = state.get("task_id")
    path = _task_path(project_root, task_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(".lock")
    if lock.is_symlink():
        raise ValueError("The task lock must be inside the project's state directory")
    # Keep one lock file per task so all writers coordinate on the same file.
    # The operating system releases the lock when the descriptor closes.
    with lock.open("a+b") as owner:
        _acquire_lock(owner, task_id)
        current = _read_record(path, task_id)
        revision = current["revision"] if current is not None else None
        if revision != expected_revision:
            raise StateConflict(f"Task {task_id!r} expected revision {expected_revision}, found {revision}")
        updated = {**state, "revision": (revision or 0) + 1}
        _validate(updated)
        _replace_record(path, updated)
        return updated
