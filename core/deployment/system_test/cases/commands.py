"""Дымовой набор команд ergoms в изолированном дереве."""

from __future__ import annotations

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from service_names import ServiceNames

from ..environment import IsolatedEnvironment
from ..report import CaseResult
from .base import SystemCase

_ALWAYS = (
    ('help', 180),
    ('db-migrate', 600),
    ('security-check', 180),
    ('status', 180),
)


class CommandsSmokeCase(SystemCase):
    name = 'commands_smoke'
    domain = 'commands'

    def run(self, env: IsolatedEnvironment) -> CaseResult:
        failed: list[str] = []
        ran: list[str] = []
        commands = list(_ALWAYS)
        if env.kind == 'docker':
            commands = [
                ('help', 180),
                ('docker-migrate', 600),
                ('security-check', 180),
                ('docker-ps', 180),
            ]
        for command, timeout in commands:
            result = env.run_ergoms(command, timeout=timeout)
            ran.append(command)
            allowed = (0, 1) if command == 'security-check' else (0,)
            if result.returncode not in allowed:
                tail = ((result.stderr or '') + (result.stdout or '')).strip().replace('\n', ' ')[-160:]
                failed.append(
                    f'{command}:{result.returncode}:{tail}' if tail else f'{command}:{result.returncode}'
                )
        log_command = 'docker-logs' if env.kind == 'docker' else 'logs'
        if env.kind == 'docker':
            log_result = env.run_ergoms(log_command, 'api', timeout=180)
        elif env.kind == 'host':
            # logs подписывается на файл через tail -F и никогда не завершает проверку.
            log_command = 'logs-status'
            log_result = env.run_ergoms(log_command, timeout=180)
        else:
            log_name = ServiceNames(env.prefix).api_dev
            log_result = env.run_ergoms(log_command, log_name, '10', timeout=180)
        ran.append(log_command)
        if log_result.returncode != 0:
            failed.append(f'{log_command}:{log_result.returncode}')
        extras: list[str] = []
        if env.kind == 'os-services':
            extras.extend(('test-redis', 'test-nginx'))
        for command in extras:
            result = env.run_ergoms(command, timeout=180)
            ran.append(command)
            if result.returncode != 0:
                failed.append(f'{command}:{result.returncode}')
        if failed:
            return CaseResult(self.name, self.domain, 'fail', ', '.join(failed))
        return CaseResult(self.name, self.domain, 'ok', ', '.join(ran))


class ConsoleCommandCase(SystemCase):
    name = 'console_command'
    domain = 'commands'
    environments = ('host',)

    def run(self, env: IsolatedEnvironment) -> CaseResult:
        # Изолируем и каталог, и исполняемые файлы от рабочей консоли и её таймера.
        checkout = env.run_dir / 'console fixture'
        options = {'ERGO_CONSOLE_ROOT': str(checkout)}
        help_result = env.run_ergoms('console', env=options, timeout=60)
        if help_result.returncode or 'ergoms console up' not in help_result.stdout:
            return CaseResult(self.name, self.domain, 'fail', 'ergoms console')
        missing = env.run_ergoms('console', 'status', env=options, timeout=60)
        if not missing.returncode:
            return CaseResult(self.name, self.domain, 'fail', 'missing checkout')
        if sys.platform.startswith('linux'):
            with TemporaryDirectory(dir=env.run_dir) as temporary:
                checkout = Path(temporary) / 'console fixture'
                (checkout / 'deploy').mkdir(parents=True)
                options['ERGO_CONSOLE_ROOT'] = str(checkout)
                for target in ('console', 'deploy/install-collector', 'deploy/live', 'deploy/install-live'):
                    launcher = checkout / target
                    launcher.write_text('#!/bin/sh\nprintf "arg=%s\\n" "$@"\n', encoding='utf-8')
                    launcher.chmod(0o700)
                for args, expected in (
                    (('up',), ('up',)),
                    (('live',), (str(env.tree_root),)),
                    (('install-live',), (str(env.tree_root),)),
                    (('changepassword', 'name with spaces'), ('changepassword', 'name with spaces')),
                    (('install-collector', 'user@api', '/opt/core'), (str(env.tree_root), 'user@api', '/opt/core')),
                ):
                    result = env.run_ergoms('console', *args, env=options, timeout=60)
                    received = [s[4:] for s in result.stdout.splitlines() if s.startswith('arg=')]
                    if result.returncode or received != list(expected):
                        return CaseResult(self.name, self.domain, 'fail', args[0])
        return CaseResult(self.name, self.domain, 'ok', 'ergoms console')
