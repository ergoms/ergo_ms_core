from __future__ import annotations

import os
import sys
from pathlib import Path

DEPLOYMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEPLOYMENT))

from cli_locale import resolve_cli_language, t  # noqa: E402
from console_tags import configure_stdio_utf8, format_console  # noqa: E402
from deployment_env import PROJECT_ROOT, read_env  # noqa: E402
from ergoms_help import render_section  # noqa: E402
from project_layout import nodejs_exe  # noqa: E402

ACTIONS = {
    'up', 'stop', 'status', 'build', 'test', 'createsuperuser', 'changepassword',
    'clearsessions', 'collect', 'install-collector', 'live', 'install-live',
}


def error(key: str, **values: str) -> int:
    message = t(key, lang=resolve_cli_language(project_root=PROJECT_ROOT), **values)
    print(format_console('error', message), file=sys.stderr)
    return 2


def main(args: list[str]) -> int:
    configure_stdio_utf8()
    configured = read_env('ERGO_CONSOLE_ROOT')
    directory = (PROJECT_ROOT / configured).resolve() if configured else PROJECT_ROOT.parent / 'ergo_ms_console'
    if not args or args[0] in ('help', '--help', '-h'):
        language = resolve_cli_language(project_root=PROJECT_ROOT)
        print(render_section(PROJECT_ROOT, 'windows' if os.name == 'nt' else 'linux', 'console', language), end='')
        socket = directory / 'virtual_env/run/console.sock'
        print(format_console('info', t('console_socket', lang=language, path=str(socket))))
        return 0

    action, *options = args
    if action not in ACTIONS or (
        action == 'install-collector' and len(options) not in (0, 2)
    ) or (options and action not in ('createsuperuser', 'changepassword', 'install-collector')):
        return error('console_usage')
    if not sys.platform.startswith('linux'):
        return error('console_linux')
    if not (directory / 'console').is_file():
        return error('console_checkout', path=str(directory))

    os.environ['ERGO_MS_ROOT'] = str(PROJECT_ROOT)
    if action == 'build':
        node = nodejs_exe(PROJECT_ROOT)
        if not node.is_file():
            return error('console_node')
        argv = [str(node), str(directory / 'client/build.mjs'), str(PROJECT_ROOT), sys.executable]
    elif action in ('collect', 'install-collector', 'live', 'install-live'):
        argv = [str(directory / 'deploy' / action), str(PROJECT_ROOT), *options]
    else:
        argv = [str(directory / 'console'), action, *options]
    try:
        os.execv(argv[0], argv)
    except OSError as exc:
        return error('console_exec', path=argv[0], reason=str(exc))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
