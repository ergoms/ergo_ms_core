#!/usr/bin/env python3
"""Передаёт правила файлов в новый локальный чат того же проекта."""

import json
import sqlite3
import sys
import time
from contextlib import closing, contextmanager
from pathlib import Path

from load_glob_rules import DELIVERY_TTL, matching_sections, select_batch
from sync_codex_rules import ROOT, RULES

PROJECTS_DB = RULES / "thread-projects.sqlite3"
RULES_BEGIN = "\n\n<project_module_rules>\n"
RULES_END = "\n</project_module_rules>"


@contextmanager
def project_cache():
    RULES.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(PROJECTS_DB, timeout=3)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS projects "
            "(session TEXT, project TEXT, checked INTEGER, PRIMARY KEY (session, project))"
        )
        yield db


def remember_local_projects(session, response):
    if response.get("isError"):
        return
    for block in response.get("content", []):
        if block.get("type") != "text":
            continue
        try:
            result = json.loads(block["text"])
        except (KeyError, ValueError):
            continue
        if not isinstance(result, dict) or not isinstance(result.get("projects"), list):
            continue
        project_ids = {
            project["projectId"] for project in result["projects"]
            if project.get("projectKind") == "local" and project.get("hostId") == "local"
            and project.get("path") and Path(project["path"]) == ROOT and project.get("projectId")
        }
        now = int(time.time())
        with project_cache() as db:
            db.execute("DELETE FROM projects WHERE session = ? OR checked < ?", (session, now - DELIVERY_TTL))
            db.executemany("INSERT INTO projects VALUES (?, ?, ?)", ((session, p, now) for p in project_ids))
        return


def is_local_target(session, target):
    if target.get("type") != "project" or target.get("environment", {}).get("type") != "local":
        return False
    if not PROJECTS_DB.is_file():
        return False
    with project_cache() as db:
        return db.execute(
            "SELECT 1 FROM projects WHERE session = ? AND project = ? AND checked >= ?",
            (session, target.get("projectId"), int(time.time()) - DELIVERY_TTL),
        ).fetchone() is not None


def attach_rules(event, arguments):
    prompt = arguments.get("prompt", "")
    if not prompt or (RULES_BEGIN in prompt and prompt.endswith(RULES_END)):
        return
    if not is_local_target(event["session_id"], arguments.get("target", {})):
        return
    lookup = {"hook_event_name": "UserPromptSubmit", "cwd": event["cwd"], "prompt": prompt}
    sections = list(matching_sections(lookup, modules_only=True))
    if not sections:
        return
    batch = select_batch(sections)
    parts = list(batch)
    if len(batch) < len(sections):
        paths = [section.splitlines()[0].removeprefix("### ") for section in sections[len(batch):]]
        parts.append("Дополнительно прочитай правила по этим путям:\n" + "\n".join(paths))
    updated = {**arguments, "prompt": prompt + RULES_BEGIN + "\n\n".join(parts) + RULES_END}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "updatedInput": updated,
        },
    }


def main():
    event = json.load(sys.stdin)
    session = event.get("session_id")
    if not session:
        return
    if event["hook_event_name"] == "PostToolUse" and event.get("tool_name") == "mcp__codex_app__list_projects":
        remember_local_projects(session, event.get("tool_response") or {})
    elif event["hook_event_name"] == "PreToolUse" and event.get("tool_name") == "mcp__codex_app__create_thread":
        result = attach_rules(event, event.get("tool_input") or {})
        if result:
            print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
