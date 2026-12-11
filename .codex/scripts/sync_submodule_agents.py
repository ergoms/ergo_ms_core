#!/usr/bin/env python3
"""Обновляет общий блок в AGENTS.md выбранных подмодулей. При запуске Codex не вызывается."""

import argparse
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START = "<!-- ERGO MS: начало общего блока -->"
END = "<!-- ERGO MS: конец общего блока -->"
LINK = re.compile(r"\]\((\.codex/[^)]+)\)")
LIMIT = 32 * 1024


def render(shared, local, prefix):
    if local.startswith(START):
        _, end, local = local.partition(END + "\n\n")
        if not end:
            raise ValueError("Повреждена граница общего блока AGENTS.md")
    shared = LINK.sub(lambda match: f"]({prefix}/{match[1]})", shared.rstrip())
    guard = (
        f"Этот блок действует в составе ERGO MS при наличии `{prefix}/.codex-project-instructions` "
        "относительно корня подмодуля. При отдельном клонировании подмодуля применяй его инструкции ниже."
    )
    result = f"{START}\n{guard}\n\n{shared}\n{END}\n\n{local}"
    if len(result.encode("utf-8")) > LIMIT:
        raise ValueError("Суммарный AGENTS.md превышает стандартный лимит Codex в 32 КиБ")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="проверить блок без записи")
    parser.add_argument("modules", nargs="+", type=Path, help="пути к инициализированным подмодулям")
    args = parser.parse_args()
    shared = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    stale = False
    for module in args.modules:
        module = (ROOT / module).resolve()
        name = module.relative_to(ROOT).as_posix()
        entry = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files", "--stage", "--", name], text=True,
        )
        if not entry.startswith("160000 ") or not (module / ".git").exists():
            parser.error(f"{name} не является инициализированным подмодулем")
        override = module / "AGENTS.override.md"
        target = override if override.is_file() and override.stat().st_size else module / "AGENTS.md"
        if target.is_symlink():
            parser.error(f"{target} является символьной ссылкой")
        prior = target.read_text(encoding="utf-8") if target.is_file() else ""
        prefix = Path(os.path.relpath(ROOT, module)).as_posix()
        content = render(shared, prior, prefix)
        if content == prior:
            continue
        if args.check:
            stale = True
            print(f"Устарел общий блок: {target.relative_to(ROOT)}")
        else:
            target.write_text(content, encoding="utf-8", newline="\n")
    return int(stale)


if __name__ == "__main__":
    raise SystemExit(main())
