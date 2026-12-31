"""Метка только для дочерних процессов этапа подготовки выпуска."""

import os

PHASE = 'ERGO_TOOLS_PHASE'


def installing() -> bool:
    return os.environ.get(PHASE) in ('setup', 'update')


def updating() -> bool:
    return os.environ.get(PHASE) == 'update'


def require_installation() -> None:
    if not installing():
        raise SystemExit('Инструменты устанавливаются только при установке или обновлении системы. '
                         'Проверка доступна через ergoms runtime-check.')
